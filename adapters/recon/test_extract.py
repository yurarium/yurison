#!/usr/bin/env python3
"""recon/extract.py: pulling dated chapter entries out of whatever a page happens to embed."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit
import extract


def main(s):
    # A date this project will store must be a real calendar date in a plausible range. Publication
    # dates outside it are parser noise, and a wrong date is worse than no date because it silently
    # reorders the feed.
    s.eq(extract.norm_date("2026-08-03"), "2026-08-03", "an ISO date passes through")
    s.eq(extract.norm_date("published 2026-8-3 by x"), "2026-08-03", "a date is found and padded")
    s.check(extract.norm_date("1200-01-01") is None, "a year before 1990 is refused")
    s.check(extract.norm_date("2026-13-01") is None, "month 13 is refused")
    s.check(extract.norm_date("2026-01-45") is None, "day 45 is refused")
    s.check(extract.norm_date("no date here") is None, "text without a date yields none")
    s.check(extract.norm_date(None) is None, "None yields none rather than raising")

    # A JAPANESE PLATFORM WRITING ITS DATES IN ENGLISH, which read as no date at all and cost
    # 上杉くんは女の子をやめたい every one of its 56 chapters. The strings are ちゃおプラス's own, from
    # its episode list: <p class="c-episode-item__date">15 Aug 2026</p>.
    s.eq(extract.norm_date("15 Aug 2026"), "2026-08-15", "a day, an English month and a year")
    s.eq(extract.norm_date("1 Aug 2026"), "2026-08-01", "a single-digit day is padded")
    s.eq(extract.norm_date("4 May 2024"), "2024-05-04", "and the three-letter month is the whole word")
    s.eq(extract.norm_date("18 July 2026"), "2026-07-18", "a month written out is the same month")
    # THE COUNTER-CASE, and it is the one that decides whether the rule is safe. A month and a year
    # is not a date, and a date guessed from one would be invented (§6). 全56話 sits beside the
    # month on the same page, so a rule taking any number before a month name would read a chapter
    # count as a day.
    s.check(extract.norm_date("May 2024") is None, "a month and a year with no day is not a date")
    s.check(extract.norm_date("Aug 2026 全56話") is None, "and a count after the year is not a day")
    s.check(extract.norm_date("15 Mai 2026") is None, "a month this does not know yields none")
    s.eq(extract.norm_date("第1話 4 May 2024 2026/07/18"), "2026-07-18",
         "where a block holds both forms the numeric one wins, as it does on every other platform")

    # One episode item as ちゃおプラス writes it, quoted from the page named above. It states this
    # one rule and no more: the date is a node of its own, the label is the next node, and the
    # strategy that walks the blocks now finds both.
    ciao = ('<li class="c-episode-items__item"><p class="c-episode-item__date">18 Jul 2026</p>'
            '<h3 class="c-episode-item__ttl">第34話</h3></li>')
    got, _sel = extract.try_markup(ciao)
    s.eq([r["date"] for r in got], ["2026-07-18"],
         "so the markup strategy reads a chapter list dated in English")

    # JSON-LD is the best case: the publisher states the structure.
    page = ('<html><script type="application/ld+json">'
            + json.dumps({"@type": "Book", "datePublished": "2026-07-01", "name": "第1話"})
            + '</script></html>')
    got = extract.try_jsonld(page)
    s.check(got is not None, "json-ld is found when present")
    s.check(extract.try_jsonld("<html>no script</html>") in (None, [], {}),
            "a page without json-ld yields nothing rather than raising")

    # entries_from_obj walks arbitrary nesting, because platforms bury the list at varying depth.
    obj = {"props": {"pageProps": {"episodes": [
        {"title": "第1話", "date": "2026-01-01"}, {"title": "第2話", "date": "2026-01-08"}]}}}
    ents = extract.entries_from_obj(obj)
    s.check(isinstance(ents, list), "walking a nested object returns a list")

    # A block flattened for the markup strategy loses the nodes that are only a counter, because a
    # like count printed beside a chapter was arriving as part of its name. The boundary between
    # nodes is what makes this safe: the count is a node, a title's own trailing number is not.
    s.eq(extract.block_text('<p class="t">3話①</p><span>26</span><span>8</span>'), "3話①",
         "a node that is only a number is left out of the flattened block")
    s.eq(extract.block_text('<p class="t">EPISODE 30</p><span>12</span>'), "EPISODE 30",
         "a number inside a longer node stays, because it is part of the name")
    s.eq(extract.block_text("<b>1,203</b><i>第4話</i>"), "第4話",
         "a count written with a thousands separator is a counter too")

    # try_markup marks a title it read off the page's own title element, so callers know not to
    # trim it. マンガPark names that element; ダ・ヴィンチニュース does not.
    s.eq(extract.named_title('<div class="episode-name">Chapter.3 第1話-3</div>'),
         "Chapter.3 第1話-3", "the page's named title element is read whole")
    s.check(extract.named_title('<span class="badge-number">第1回</span>'
                                '<h2 class="ttl"><a href="/x">タイトル</a></h2>') is None,
            "ダ・ヴィンチニュース names neither its badge nor its heading, so nothing is read exactly")
    s.check(extract.named_title('<p class="lead">連載中</p>') is None,
            "an element with no chapter label in it is not a title")

    rows, sel = extract.try_markup(
        '<ul><li><p class="chapterTitle">第1話</p><span>26</span>'
        '<div class="date">2026/01/05</div></li>'
        '<li><p class="chapterTitle">第2話</p><span>8</span>'
        '<div class="date">2026/01/12</div></li></ul>')
    s.check(all(r.get("exact") for r in rows),
            "rows read off a named title element are marked exact")
    s.check(all(r["title"] in ("第1話", "第2話") for r in rows),
            "and carry the name the page wrote, with no counter attached")
    s.check(sel and sel.get("tag"), "the container it keyed on is still reported")

    # Commented-out markup is not content. コミックノヴァ leaves a promo box for another work inside
    # a comment, and it was being stored as the chapter '更新！ 第8話 -->'.
    commented = ('<!-- <div class="episode-name">第8話</div><time>2020/12/25</time> -->'
                 '<ul><li><div class="episode-name">第1話</div><time>2023/08/11</time></li>'
                 '<li><div class="episode-name">第2話</div><time>2023/08/25</time></li></ul>')
    got, _ = extract.try_markup(commented)
    s.check(all("第8話" not in r["title"] for r in got),
            "a chapter that exists only inside an HTML comment is not extracted")

    # A SIDEBAR IS NOT THE WORK'S LIST, however long it is. マイナビニュース's work page ranks other
    # columns in `li.c-sideRanking_listNode`, three of them dated and numbered like chapters, and the
    # strips themselves are 【漫画】 headlines with no number at all.
    side = "".join(f'<li class="c-sideRanking_listNode"><a>相談室 第{k}回 バイクのオイル</a>'
                   f'<span>2026/10/{k:02d}</span></li>' for k in (5, 6, 7))
    own = ('<li class="episode"><a>第1話 わたしは車の妖精です</a><span>2023/11/28</span></li>'
           '<li class="episode"><a>第2話 わたしの得意技</a><span>2023/11/28</span></li>')
    got, sel = extract.try_markup("<ul>" + side + own + "</ul>")
    s.eq([r["date"] for r in got], ["2023-11-28", "2023-11-28"],
         "a ranking sidebar is passed over for the work's own list beside it")
    s.eq(extract.try_markup("<ul>" + side + "</ul>")[0], [],
         "and alone it is nothing, not the chapters")
    s.eq(len(extract.try_markup('<ul><li class="relative"><a>第1話</a><span>2021/06/14</span></li>'
                                '<li class="relative"><a>第2話</a><span>2021/06/28</span></li></ul>')[0]),
         2, "while GANMA!'s `relative`, which is positioning, is read as before")
    s.eq(len(extract.try_markup('<section class="container--exists-side"><ul>'
                                '<li class="episode"><a>第1話</a><span>2023/09/22</span></li>'
                                '<li class="episode"><a>第2話</a><span>2023/10/27</span></li>'
                                '</ul></section>')[0]),
         2, "nor is COMIC熱帯's page, whose layout wrapper says it has a side column")
    s.eq(extract.drop_furniture('<p>a</p><div class="ranking"><div>x</div>'), '<p>a</p><div class="ranking"><div>x</div>',
         "and a sidebar that never closes is left in rather than taking the page with it")


    # ── A PLATFORM THAT LISTS ITS CHAPTERS AND PRINTS NO DATE ────────────────────────────────
    #
    # コミックエッセイ劇場 lists ten 第N話 entries and states no date on the listing, on an episode
    # page, in its metadata or in its JSON-LD, which is a breadcrumb; てれびくんヒーローコミックス
    # lists seven the same way. Every other extractor here pairs a label with a date and drops a
    # label that has none, so both platforms read as having no chapter list rather than no dates.
    page = ('<a href="/read/a1006/entry-51538.html">第１０話 大きい私と過去</a>'
            '<a href="/read/a1006/entry-51537.html">第９話 小さな私とバイト仲間</a>'
            '<a href="/about/">この作品について</a>')
    got = extract.try_labels(page, "https://www.comic-essay.com/episode/a1006/")
    s.eq([g["title"] for g in got], ["第１０話 大きい私と過去", "第９話 小さな私とバイト仲間"],
         "the chapters a page lists, and not the page's other links")
    s.eq({g["date"] for g in got}, {None},
         "and no date is invented for a platform that states none")

    # A RELATIVE LINK IS ALREADY UNDER THIS WORK'S ADDRESS. てれびくんヒーローコミックス writes its
    # chapters as `episode-010/`, which carries no key to match, and requiring one threw away every
    # chapter it has.
    s.eq([g["title"] for g in extract.try_labels(
        '<a href="episode-010/">10話</a><a href="episode-009/">9話</a>',
        "https://televikun-super-hero-comics.com/rensai/gokumonnadeshiko/")],
        ["10話", "9話"], "a relative link is this work's own chapter")

    # AND AN ABSOLUTE ONE THAT NAMES ANOTHER WORK IS NOT. マンガボックス puts a carousel of other
    # serials on every reader page, and 53 chapter labels came back for a work that has none of
    # them: `38話 放課後インスタントXXX` is a different work's thirty-eighth chapter.
    s.eq(extract.try_labels(
        '<a href="https://www.mangabox.me/reader/999999/">38話 放課後インスタントXXX</a>',
        "https://www.mangabox.me/reader/262412/"), [],
        "another work's chapter is not this work's, however chapter-shaped it reads")

    # THE COUNTER WORD IS THE WORK'S OWN CHOICE. おやすみシェヘラザード counts in 夜, one night per
    # instalment, so やわらかスピリッツ listed ten chapters that nothing here matched and the
    # platform was recorded as offering none.
    s.check(extract.CHAPTERISH.search("第5夜 『アウトレイジ』"), "a work that counts in nights")
    s.check(extract.CHAPTERISH.search("第12話"), "and the ordinary counter still matches")
    s.check(not extract.CHAPTERISH.search("千夜一夜物語"),
            "while a title that merely contains the word is not a chapter label")

    # ── PAGE FURNITURE STOPS ARRIVING INSIDE A CHAPTER'S NAME ─────────────────────────────────
    #
    # A run of tag boundaries collapses to ONE space in `try_pairs`, so the `\s{2,}` split almost
    # never fires and whatever sits beside a chapter in the markup lands inside its label. Three
    # shapes reached readers from 裏サンデー: an access badge, the reader page's own heading with the
    # work's title after a separator, and the pager.
    def one(html):
        got = extract.try_pairs(html)
        return got[0]["title"] if got else None

    s.eq(one('<li><span>第14話(後編)</span><i>剣が峰</i><b>無料</b><time>2026/08/13</time></li>'),
         "第14話(後編) 剣が峰",
         "an access badge is cut off and the chapter keeps its own subtitle")
    s.eq(one('<li><span>最終話</span><i>卒業式</i><b>先読</b><time>2024/11/10</time></li>'),
         "最終話 卒業式", "and so is 先読, which marks a chapter readable early rather than naming one")
    s.eq(one('<h1>第1話 出遭い | 妖怪殲滅のサイコリリー</h1><time>2023/10/19</time>'),
         "第1話 出遭い",
         "the reader page's heading loses the work's title, which follows the separator every site "
         "uses for one")

    # THE PAGER IS NOT A CHAPTER AT ALL, so it is refused rather than trimmed. `CHAPTERISH` sees the
    # `10話` in 「10話ずつ」 and paired it with whatever date came next, which produced a release on
    # five of six 裏サンデー pages. まんがライフWIN banners 「27話分無料」 for the same reason.
    s.eq(extract.try_pairs('<div>表示件数</div><div>10話ずつ</div><time>2025/07/04</time>'), [],
         "ten chapters at a time is a display control and names no instalment")
    s.eq(extract.try_pairs('<div>27話分無料</div><time>2026/06/15</time>'), [],
         "nor does a banner counting how many are free")
    s.eq(extract.try_pairs('<div>１話先まで</div><time>2026/12/01</time>'), [],
         "nor does アルファポリス's notice of how far ahead a reader may go")
    s.check(extract.PAGER.search("10話ずつ") and extract.PAGER.search("27話分")
            and extract.PAGER.search("１話先まで"),
            "each counts instalments, and the word after the counter is what says so")
    s.check(not extract.PAGER.search("第10話") and not extract.PAGER.search("最終話"),
            "while an ordinary chapter and a finale are not counts of anything")

    # A READER'S COMMENT NAMING A CHAPTER IS NOT ONE. 裏サンデー printed it beside the list, dated.
    comment = "1話の作風と過去作似てんのかな？って過去作調べたら全然違くて（中身も）最高でした"
    s.eq(extract.try_pairs(f"<div>{comment}</div><time>2026/10/03</time>"), [],
         "a sentence that opens by talking about chapter 1 is not chapter 1")
    s.check(not extract.REFERENCE.search("番外編　41話のその後"),
            "a side story set after chapter 41 says what it is first, and stays")
    s.check(not extract.REFERENCE.search("第9話の3") and not extract.REFERENCE.search("9話の3"),
            "and a chapter's numbered part is a part, with or without its 第")
    s.eq([g["title"] for g in extract.try_pairs("<div>第1話 出遭い</div><time>2023/10/19</time>")],
         ["第1話 出遭い"], "while an ordinary chapter still pairs with its date")

    # FURNITURE IS NOT A CHAPTER LIST. A page that only offers a button says nothing about how many
    # chapters it has, and the two-episode minimum is what refuses one row.
    s.eq(extract.try_labels('<h2>第1話を読む</h2><p>第2話 とても長い</p>', "https://x.jp/works/1"), [],
         "a label outside an anchor is not a chapter a reader can open")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "recon.extract"))
