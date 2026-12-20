#!/usr/bin/env python3
"""bookwalker_shelf.py: reading a shop's yuri shelf without reading a classification into it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import bookwalker_shelf as bs  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import testkit  # noqa: E402

COVERS = ["adapters/recon/bookwalker_shelf.py", "adapters/shelfingest.py"]

import fixtures  # noqa: E402

# REAL PAGES, CUT. The volume store's tile has been the shop's since December 2026; the invented
# rows these tests held were of the template before it, and a parser can only be shown to read a
# page against the page. Each fixture says where it came from and why it was cut where it was:
# data/fixtures/bookwalker/shelf-first-five.fixture,
# data/fixtures/bookwalker/series-list-last-row.fixture and
# data/fixtures/bookwalker/search-results-and-related.fixture, named in full so test.py keys this
# suite on them.
SHELF = fixtures.load("bookwalker/shelf-first-five")
SERIES_LIST = fixtures.load("bookwalker/series-list-last-row")
SEARCH = fixtures.load("bookwalker/search-results-and-related")

# Quoted from https://bookwalker.jp/tag/14/?wa=1 on 2026-08-04. A different template for a
# different store, and this one prints the author.
WA_ROW = '''
<div class="o-tile--series o-warensai-tile"><div class="o-tile-inner"><div class="o-tile-book-info">
  <div class="m-thumb-box"><a class="a-thumb-img" href="https://bookwalker.jp/series/312229/">
    <span class="a-ttsk-label-logo" aria-label="タテスクコミック" role="img"></span>
    <img class="lazy" alt="やがて君になる【タテスク】（タテスクコミック）"/></a></div>
  <h2 class="o-tile-ttl">
    <a href="https://bookwalker.jp/series/312229/">やがて君になる【タテスク】（タテスクコミック）</a>
  </h2>
  <p class="o-tile-book-author">仲谷 鳰</p>
</div>
<div class="o-tile-under-box"><p class="o-tile-count">シリーズ115冊</p></div>
</div></div>
'''

def main(s):
    rows = bs.parse_listing(SHELF)
    s.eq(len(rows), 5, "five tiles on the cut page, five rows out")

    a, _b, c, d, e = rows
    s.eq(a["id"], "203612", "a series tile is identified by its series id")
    s.eq(a["id_kind"], "series", "and says so")
    # THE TRAP THIS AVOIDS. The same tile's title links to the uuid of a volume. Taking that as the
    # row's identity files a series under one of its volumes.
    s.eq(a["url"], "https://bookwalker.jp/series/203612/",
         "the series URL, not the volume's, even though the tile links to both")
    s.eq(a["volumes"], 3, "the shop counts the volumes for us")
    s.eq(a["author"], "著：桜庭友紀", "and the tile now names an author, which the row takes")
    s.eq(a["completed_marker"], False, "no marker on a series the shop does not call finished")
    s.eq(d["title"], "相方システム", "the imprint comes off a series title")
    s.eq((d["imprint"], d["imprint_in_title"]), ("ガレットワークス", "ガレットワークス"),
         "and is kept, from the label line, with what the title said beside it")

    s.eq(c["id_kind"], "detail", "a standalone volume is identified by its uuid")
    s.eq(c["id"], "42c3e217-cdd1-43bf-99c0-7759fbb651e1", "which is the one its title links to")
    s.eq(c["imprint"], "BLIC-GL", "with the imprint from the label line")
    s.eq(c["imprint_in_title"], None, "and nothing claimed to have come from its title")

    # THE SHOP RENDERS AN ABSENT IMPRINT AS ――, and 143 rows on this shelf had one when this was
    # first measured. Stored as written it is a publisher called "――" on a seventh of the shelf,
    # which is the plausible wrong value STANDING-INSTRUCTIONS §4 is about. Absence is a state.
    s.check("――" in SHELF, "the fixture holds the shop's rendering of no imprint")
    s.eq(e["imprint"], None, "no imprint is no imprint, not a publisher named ――")

    found = bs.parse_listing(SEARCH)
    s.eq([r["id"] for r in found], ["54921", "186141"], "a search reads its own results")
    s.eq([r["completed_marker"] for r in found], [True, False],
         "and the 完結 label on the tile that carries it, on that tile alone")
    # THE COUNTER-CASE FOR THE ROW'S END. The shop draws a carousel of related series under the
    # results with the same card, each tile with a series id of its own. A row that runs past its
    # own closing div, as the last row did until 2026-08-06, takes one of them as its identity.
    s.check(SEARCH.count("data-series-id=") > 2, "the fixture keeps a related series after the results")
    s.eq(found[-1]["volumes"], 2, "and the last result keeps its own count, not the carousel's")
    s.eq(len(bs.tiles(SEARCH)), 2, "the carousel is not a result")

    # A SERIES' OWN LIST, where every tile is a volume and the last one is the oldest. The row
    # this used to drop is the volume `first_publication` is chosen from.
    vols = bs.parse_listing(SERIES_LIST)
    s.eq([r["id_kind"] for r in vols], ["detail", "detail"], "two volumes, both read")
    s.eq(vols[-1]["id"], "bc115f65-ed0d-4802-822a-594935f9ad47",
         "the last row survives, with its own uuid")
    s.eq(bs.total(SERIES_LIST), 2, "and the shop's count agrees with what was read")

    # A PAGE THAT STATES ROWS AND YIELDS NONE IS A TEMPLATE THAT MOVED. The walk ends a listing at
    # the first empty page, so from 2026-12-03 every listing ended at page one and every pass said
    # it had finished. The page past the end states no rows and is still an empty answer.
    try:
        bs.parse_listing('<p class="old-count">1～60件目/全2153件</p><div class="m-book-item ">x</div>')
        s.check(False, "a stated count with no tile this reader knows raises")
    except bs.TemplateMoved:
        s.check(True, "a stated count with no tile this reader knows raises")
    # AND A PARTIAL MOVE, on the real shelf: the title link renamed while every other class stays.
    # A guard asking whether some class is still on the page would have let this through as empty.
    moved = SHELF.replace("t-o-heading-book-title__link", "t-o-heading-book-title__anchor")
    s.check(moved != SHELF and bs.total(moved), "the shelf fixture states its count and links titles")
    for name, read in (("the shelf", bs.parse_listing), ("the shop query", bs.tiles)):
        try:
            read(moved)
            s.check(False, f"{name} raises on a renamed title link")
        except bs.TemplateMoved:
            s.check(True, f"{name} raises on a renamed title link")
    # A TILE THAT KEEPS ITS TITLE AND LOSES ITS IDENTITY. A series tile links its first volume as
    # well, so a renamed `data-series-id` would not empty the row: it would file the series under
    # that volume's uuid, and the shelf would hold a volume where a series was.
    s.check("--series" in SHELF and 'data-series-id="' in SHELF, "the shelf fixture holds series tiles")
    for name, page in (("a renamed series id", SHELF.replace('data-series-id="', 'data-series-key="')),
                       ("a series tile with no link at all",
                        SHELF.replace('data-series-id="', 'data-series-key="')
                             .replace('href="https://bookwalker.jp/de', 'href="https://bookwalker.jp/xx'))):
        try:
            bs.tiles(page)
            s.check(False, f"{name} raises rather than filing the row under something else")
        except bs.TemplateMoved:
            s.check(True, f"{name} raises rather than filing the row under something else")
    # AND A VOLUME TILE THAT LOSES ITS LINK, which has no series id to lose first.
    unlinked = SERIES_LIST.replace('href="https://bookwalker.jp/de', 'href="https://bookwalker.jp/xx')
    s.check(unlinked != SERIES_LIST and "--series" not in SERIES_LIST,
            "the series list holds volume tiles only, each linking its volume")
    try:
        bs.tiles(unlinked)
        s.check(False, "a volume tile with no link raises rather than becoming a row with no id")
    except bs.TemplateMoved:
        s.check(True, "a volume tile with no link raises rather than becoming a row with no id")
    vols_only = bs.tiles(SERIES_LIST)
    s.check(vols_only and all(t["uuid"] and not t["series_id"] for t in vols_only),
            "a volume tile, which has no series id to lose, still reads")
    # A COUNT PAST A THOUSAND keeps its separator, as the shop prints large numbers.
    thousand = SEARCH.replace("シリーズ8冊", "シリーズ1,024冊", 1)
    s.check(thousand != SEARCH, "the search fixture prints a series volume count")
    s.eq(bs.tiles(thousand)[0]["volumes"], 1024, "シリーズ1,024冊 is 1024 volumes, not 1")
    s.eq(bs.parse_listing(""), [], "no page, no rows")

    # THE FILE CARRIES THE CREDIT LINE SPLIT INTO PEOPLE, which is what shelfingest admits a work
    # on. The line alone, `原作：… 作画：…`, became one name holding the second role.
    import shelfingest
    import tempfile
    import yaml
    row = {"listing": "manga", "id": "1", "id_kind": "series", "title": "作品",
           "author": "原作：桃田　ロウ 作画：甘城なつき"}
    with tempfile.TemporaryDirectory() as d:
        out = pathlib.Path(d) / "shelf.yaml"
        bs._write(str(out), {"retrieved": "2026-12-20", "listings": {}, "pages": {}, "facets": {},
                             "excluded": {}, "items": {("manga", "1"): row}})
        got = yaml.safe_load(out.read_text())["items"][0]
    s.eq(got["authors"], ["桃田　ロウ", "甘城なつき"], "each person in the credit line, roles removed")
    s.eq(shelfingest.normalise(got, "bookwalker.jp")["authors"], ["桃田 ロウ", "甘城なつき"],
         "and the ingest admits the work under both of them, at its own width")
    s.eq(bs.parse_listing("<p>全0件</p>"), [], "and a listing that states none has none")

    w = bs.parse_warensai(WA_ROW)
    s.eq(len(w), 1, "the 話・連載 store parses too")
    s.eq(w[0]["author"], "仲谷 鳰", "and this template prints the author")
    s.eq(w[0]["kind_tag"], "タテスク", "a タテスク badge is a fact about the row")
    s.eq(w[0]["id"], "312229", "with a series id like the other store")

    # THE COUNTER-CASE FOR THE IMPRINT SPLIT, checked before believing the rule. Half-width
    # parentheses appear inside real titles and stripping them renames the work; only the
    # full-width pair the shop appends is an imprint.
    s.eq(bs.split_imprint("ヒロイン(仮)"), ("ヒロイン(仮)", None),
         "half-width parentheses are part of the title")
    s.eq(bs.split_imprint("MURCIÉLAGO -ムルシエラゴ-"), ("MURCIÉLAGO -ムルシエラゴ-", None),
         "and a title with no bracket keeps all of itself")
    s.eq(bs.split_imprint("作品名（レーベル）"), ("作品名", "レーベル"), "while the shop's suffix comes off")
    s.eq(bs.split_imprint("（分冊版）（orSiS）"), ("（分冊版）", "orSiS"),
         "and only the last one comes off, because 分冊版 is not a label")

    s.eq(bs.censored_marker("百合えっち短編集"), None,
         "sexual content is not the test; this shelf is all-ages and the work is already held")
    s.eq(bs.censored_marker("【棒消し修正版】作品名"), "棒消し",
         "an edition re-cut to clear the filter is the adult work under another cover")
    s.eq(bs.censored_marker("作品名【Ｒ－１８版】"), "R18版", "full-width and hyphenated alike")
    s.eq(bs.censored_marker("作品名 全年齢版"), "全年齢版",
         "and a work needing an all-ages edition had an adult one first")

    s.eq(bs.author_names("漫画: 千種みのり 他"), ["千種みのり"],
         "the role prefix and the 他 that closes a truncated list are not part of a name")
    s.eq(bs.author_names("原作: 桃田　ロウ 作画: 甘城なつき"), ["桃田　ロウ", "甘城なつき"],
         "two roles, two people")
    # THE COUNTER-CASE. Splitting on whitespace would cut 桃田　ロウ in half, and most of the pen
    # names on this shelf carry an ideographic space in exactly that position.
    s.eq(bs.author_names("著: 森島 明子"), ["森島 明子"], "a name keeps the space inside it")
    s.eq(bs.author_names("アンソロジー"), ["アンソロジー"],
         "and an unattributed anthology is recorded as what the shop said, not dropped")
    # 編 is a role too, and a rule that only knew 編集 filed one row's author as
    # "編: コミックニュータイプ", which is a colon and a magazine rather than a person.
    s.eq(bs.author_names("編: コミックニュータイプ"), ["コミックニュータイプ"],
         "the editor prefix comes off like any other role")
    s.eq(bs.author_names(""), [], "an empty field names nobody")

    # THE CAP IS SPENT ON THE NAMES THAT NEED IT. A kana name answers itself and a Latin name has
    # no kana reading to state, so neither should consume a lookup.
    s.eq(bs.reading_route("あとき"), "surface", "kana is its own reading")
    s.eq(bs.reading_route("ｋｉｒｅｒｏ"), "latin", "full-width Latin is still Latin")
    s.eq(bs.reading_route("Rion Nomiya"), "latin", "and so is a romanised pen name")
    s.eq(bs.reading_route("桜庭友紀"), "lookup", "a name with kanji in it needs somebody to state it")
    s.eq(bs.reading_route("若（わか）"), "lookup",
         "and so does one that only looks settled: the kanji is still unread")
    s.eq(bs.reading_route(""), None, "no name, no route")

    s.eq(bs.shelf_authors([{"author": "著: 森島 明子", "title": "作品A"},
                           {"author": "著: 森島 明子", "title": "作品B"},
                           {"author": None, "title": "作品C"}]),
         {"森島 明子": ["作品A", "作品B"]},
         "one person, both their works, and a row naming nobody contributes nobody")

    s.eq(bs.total(SHELF), 2219, "the shop states the size of the shelf")
    s.eq(bs.total("<html>no count</html>"), None, "and where it does not, the answer is not a guess")

    # A REFRESH WALKS EVERYTHING AGAIN AND FORGETS NO ROW. The checkpoints go; the rows stay; the
    # facet ids of the last walk come back to be joined with this one's.
    st = {"retrieved": "2026-08-04", "listings": {"manga": {"stated": 2153}},
          "pages": {"manga": {1, 2, 3}}, "excluded": {"no_id": 2},
          "facets": {"completed": {"label": "完結", "url": "u", "stated": 5, "ids": {"a", "b"}}},
          "items": {("manga", "a"): {"id": "a", "title": "A"}}}
    new, old = bs.refreshed(st, "2026-10-16")
    s.eq((new["pages"], new["facets"], new["excluded"], new["retrieved"]),
         ({}, {}, {}, "2026-10-16"), "the page and facet checkpoints are cleared")
    s.eq(list(new["items"]), [("manga", "a")], "every row already held is kept")
    s.eq(old, {"completed": {"a", "b"}}, "and the last walk's facet ids are handed back")
    s.eq(st["pages"], {"manga": {1, 2, 3}}, "the state passed in is not changed")


if __name__ == "__main__":
    raise SystemExit(testkit.run(main, pathlib.Path(__file__).name))
