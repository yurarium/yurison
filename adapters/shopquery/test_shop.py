#!/usr/bin/env python3
"""shop.py: the shop answers what it stocks, and a title alone is never a join."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import testkit                                                                 # noqa: E402
from shopquery import capture, shop                                            # noqa: E402

# shop.tiles is the shelf's reader, so a change there must re-run this suite.
COVERS = ["adapters/shopquery/shop.py", "adapters/shopquery/capture.py",
          "adapters/recon/bookwalker_shelf.py"]

import fixtures                                                                # noqa: E402

# A REAL SEARCH, CUT. The tile is the shelf's, read by `bookwalker_shelf.tiles`; the fixture says
# where it came from and why the related carousel under the results was kept.
# data/fixtures/bookwalker/search-results-and-related.fixture, named in full so test.py keys
# this suite on it.
SEARCH = fixtures.load("bookwalker/search-results-and-related")

# WHAT A TILE GAVE FOR AN AUTHOR SEARCH on 2026-08-07, as rows. The search for 卯花りりか answered
# コンカフェ嬢は恋を着る and also なかよし, the magazine she has drawn in. That second row is the
# whole reason `pick` exists, and `pick` reads these fields and no markup.
AUTHOR_ROWS = [
    {"series_id": "490418", "series_url": "https://bookwalker.jp/series/490418/list/",
     "title_listed": "コンカフェ嬢は恋を着る（ＦＵＺコミックス）", "imprint": "ＦＵＺコミックス",
     "volumes_stated": 3, "completed_marker": True,
     "volume_urls": ["https://bookwalker.jp/de286eb300-ea25-41f1-8918-aee33bfeeead/"]},
    {"series_id": "46180", "series_url": "https://bookwalker.jp/series/46180/list/",
     "title_listed": "なかよし（なかよし）", "imprint": "なかよし", "volumes_stated": None,
     "completed_marker": False,
     "volume_urls": ["https://bookwalker.jp/dea987c8ae-e9a5-4311-9030-65e562c6dbc5/"]},
]

# Saved from https://bookwalker.jp/de286eb300-ea25-41f1-8918-aee33bfeeead/ on 2026-08-07, trimmed to
# the 作品情報 rows. NO ISBN APPEARS ANYWHERE ON THE PAGE, which is the fact that decides how
# by_shop_query.py has to reach the bibliography.
VOLUME_PAGE = """
<dl class="t-c-detail-about-information">
<dt>シリーズ</dt><dd><a href="/series/490418/">コンカフェ嬢は恋を着る（ＦＵＺコミックス）</a></dd>
<dt>著者</dt><dd><a href="/author/1/">卯花りりか</a>(著)</dd>
<dt>レーベル</dt><dd><a href="/label/1/">ＦＵＺコミックス</a></dd>
<dt>出版社</dt><dd><a href="/company/1/">芳文社</a></dd>
<dt>底本発行日</dt><dd>2024/11/1</dd>
<dt>配信開始日</dt><dd>2024/11/5</dd>
</dl>
"""

# The same page for a digital-only edition, which states no 底本発行日 because there is no printed
# book behind the file. 底本 is on 47 of the first 100 volume pages read, so this half is not an
# edge case: it is the half the national bibliography will hold nothing about.
DIGITAL_ONLY = """
<dl class="t-c-detail-about-information">
<dt>著者</dt><dd><a href="/author/2/">ぴりぷん</a>(著)</dd>
<dt>レーベル</dt><dd><a href="/label/2/">ライトリーズン</a></dd>
<dt>出版社</dt><dd><a href="/company/2/">ライトリーズン</a></dd>
<dt>配信開始日</dt><dd>2023/2/10</dd>
</dl>
"""

def main(s):
    rows = shop.tiles(SEARCH)
    s.eq(len(rows), 2, "both results are read, and the related titles under them are not")
    first = rows[0]
    s.eq(first["series_id"], "54921", "the series the tile identifies")
    s.eq(first["title_listed"], "やがて君になる（電撃コミックスNEXT）", "the title as listed")
    s.eq(first["imprint"], "電撃コミックスNEXT", "the shop prints the publisher's own label")
    s.eq(first["volumes_stated"], 8, "and how many volumes it stocks")
    s.eq(first["completed_marker"], True, "完結 on the tile, which costs no extra request")
    s.eq(first["volume_urls"], ["https://bookwalker.jp/de9eef5254-35d4-4d29-9ee1-a8ab024d66d3/"],
         "with a link to the volume its title opens, which is where the capture reads 底本発行日")
    s.eq(rows[1]["completed_marker"], False,
         "and a running series carries no marker, so the tag distinguishes")

    s.eq(shop.tiles(""), [], "an empty answer produces no row")
    # ONE TITLE LINK GONE FROM THE REAL PAGE: that tile gives no row and the other still does. A row
    # full of Nones would be worse than no row, because the capture would store a hit naming no work.
    title_link = r'<a\b[^>]*t-o-heading-book-title__link[^>]*>.*?</a>'
    one_gone = re.sub(title_link, "", SEARCH, count=1, flags=re.S)
    s.check(one_gone != SEARCH, "the fixture holds the title links this check removes")
    s.eq([t["series_id"] for t in shop.tiles(one_gone)], ["186141"],
         "a tile whose title block is missing produces no row, and its neighbour is still read")
    # EVERY TITLE LINK GONE, on a page that still states its count: a template that moved, which
    # the query must hear as a failure rather than as the shop answering nothing.
    untitled = re.sub(title_link, "", SEARCH, flags=re.S)
    try:
        shop.tiles(untitled)
        s.check(False, "a page stating a count and yielding no tile raises TemplateMoved")
    except shop.TemplateMoved:
        s.check(True, "a page stating a count and yielding no tile raises TemplateMoved")

    rows = AUTHOR_ROWS
    # THE FILTER. An author search answers with everything that author is on, and only one of the
    # two names the work. Without this the capture would store なかよし as a print edition of
    # コンカフェ嬢は恋を着る, which is the wrong-join class this whole route is built around.
    kept = shop.pick(rows, "コンカフェ嬢は恋を着る")
    s.eq(len(kept), 1, "only the result whose title names the work is kept")
    s.eq(kept[0]["series_id"], "490418", "and it is the right one")
    s.eq(shop.pick(rows, "citrus"), [], "a work the shop does not stock keeps nothing")

    # The imprint the shop appends to a series name has to fold away, or every FUZ work misses.
    s.eq(shop.title_agrees("コンカフェ嬢は恋を着る（ＦＵＺコミックス）", "コンカフェ嬢は恋を着る"),
         True, "the appended imprint is bracketed matter and folds away")
    s.eq(shop.title_agrees("トワ・エ・モア", "トワ・エ・モア"), True, "identical titles agree")
    s.eq(shop.title_agrees("citrus+", "citrus"), True,
         "and a title extending ours agrees, which is why a person still has to")
    s.eq(shop.title_agrees("なかよし（なかよし）", "コンカフェ嬢は恋を着る"), False,
         "an unrelated series does not")
    s.eq(shop.title_agrees("", "コンカフェ嬢は恋を着る"), False, "and an empty title agrees with nothing")

    got = shop.details(VOLUME_PAGE)
    s.eq(got["author"], "卯花りりか(著)", "the credit, as the shop writes it")
    s.eq(got["imprint"], "ＦＵＺコミックス", "the imprint")
    s.eq(got["publisher"], "芳文社", "the publisher, which is the field a bibliography agrees on")
    s.eq(got["printed"], "2024/11/1",
         "底本発行日, which is the shop saying a printed book exists with no bibliography involved")
    s.eq(got["delivered"], "2024/11/5", "and the date the file went on sale, which is not a "
                                        "publication date and is never offered as one")
    s.eq(shop.details(DIGITAL_ONLY)["printed"], None,
         "a digital-only edition states none, which is why MADB can hold nothing about it")
    s.eq(shop.details(DIGITAL_ONLY)["delivered"], "2023/2/10",
         "and the two fields are not confused for each other")
    s.eq(shop.names(got["author"]), {"卯花りりか"}, "one credit reads as one person")

    # THE SHOP'S SEPARATOR BETWEEN TWO PEOPLE IS THE ROLE BRACKET. Read as written, this line is
    # one person called 桃田ロウ文尾文塩こうじ, who agrees with nobody, and three of the first twelve
    # works asked were refused exactly that way.
    s.eq(shop.names("桃田 ロウ(原作) 文尾文(作画) 塩こうじ(キャラクター原案)"),
         {"桃田ロウ", "文尾文", "塩こうじ"}, "a collaboration reads as the people in it")
    s.eq(shop.names("狗之餌(原作) 廃狼(作画)"), {"狗之餌", "廃狼"},
         "which is what makes 妖怪殲滅のサイコリリー agree with the credit this database holds")
    s.eq(shop.classify("狗之餌(原作) 廃狼(作画)", "狗之餌 / 廃狼"), "creator",
         "so the hit is a join and not a candidate")
    s.eq(shop.names("卯花りりか"), {"卯花りりか"}, "and a credit with no bracket is untouched")

    # THE JOIN RULE, AND THE COUNTER-CASE IT EXISTS FOR. A title that agrees and a person who does
    # not is a candidate and never a join.
    s.eq(shop.classify(got["author"], "卯花りりか"), "creator",
         "a shared person is what makes a hit a join")
    s.eq(shop.classify(got["author"], "卯花りりか,中村朱里"), "creator",
         "and one shared person out of several is enough")
    s.eq(shop.classify("大友克洋(著)", "菅野マナミ"), "title-only",
         "two different people on one title is a candidate, never a join")
    s.eq(shop.classify(None, "卯花りりか"), "title-only",
         "a shop that printed no credit cannot agree")
    s.eq(shop.classify(got["author"], None), "title-only",
         "and neither can a work this database credits to nobody")

    # THE CEILING ON SILENCE. This shop answers a query matching nothing with 404, so a run being
    # refused produces a note for every work, clears the completeness floor, and writes a file
    # saying the shop stocks nothing. The two kinds of silence have to be told apart or the guard
    # is blind exactly where its subject is (STANDING-INSTRUCTIONS §14b).
    refused = {"hits": [], "notes": ["author query answered nothing",
                                     "title query answered nothing"]}
    answered = {"hits": [], "notes": ["author query returned no title this database recognises"]}
    s.eq(capture.silenced([refused, refused]), 2, "a shop that refused every query is counted")
    down = {"hits": [], "notes": ["author query failed: URLError", "title query failed: URLError"]}
    s.check(capture.unanswered(down), "a work whose every query failed was not answered")
    s.check(not capture.unanswered({"hits": [], "notes": ["author query answered nothing"]}),
            "while one the shop answered with nothing was")
    s.eq(capture.silenced([answered, answered]), 0,
         "a shop that answered and named something else is not, because it answered")
    s.eq(capture.silenced([{"hits": [{"agreement": "creator"}], "notes": []}]), 0,
         "and neither is a work the shop stocks")
    s.check(capture.SILENCE_CEILING < 1.0,
            "the ceiling is a share the run can exceed, not a formality")

    # ── THE WORKLIST COMES FROM THE STORE, WHICH IS WHAT THE DEFAULT HAS TO SAY ───────────────
    #
    # `gap_works` has answered from the store since §11 and its default went on naming
    # `data/build/series.json`, which §13 stopped writing. Every update run since died on
    # FileNotFoundError before asking one shop, under `continue-on-error` where nothing looked, so
    # the pass reported nothing and was doing nothing. A default naming a file the build does not
    # write is the failure this asserts against, and a named path stays supported for running the
    # pass against an older build.
    s.eq(capture.SERIES, None,
         "no file is named by default, so the question reaches the store")
    s.check("data/build" not in str(capture.SERIES),
            "and in particular not a path the compile stopped writing")

    s.eq(shop.query_url("卯花りりか"),
         "https://bookwalker.jp/search/?word=%E5%8D%AF%E8%8A%B1%E3%82%8A%E3%82%8A%E3%81%8B&qcat=2",
         "the マンガ store, which is the same restriction the shelf capture used")


    # A RUN TOO SMALL TO JUDGE IS REFUSED ONLY WHEN EVERYTHING WAS SILENT.
    s.check(not capture.refusing(1, 2), "one silent work in two is a shop answering")
    s.check(capture.refusing(2, 2), "two in two is not")
    s.check(capture.refusing(4, 10), "and a large run over the ceiling is refused as before")
    s.check(not capture.refusing(3, 10), "under it is not")


if __name__ == "__main__":
    suite = testkit.Suite("shopquery/shop.py")
    main(suite)
    raise SystemExit(suite.report())
