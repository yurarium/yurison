#!/usr/bin/env python3
"""remaining/releases.py: the fallback routes, and the label-trimming they all need.

COVERS = ['adapters/remaining/releases.py']
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit
import releases as rm

# WHICH OTHER CAPTURE HOLDS A WORK is read from a registry and a capture tree of the test's own,
# never from the checkout's, which would make an answer here depend on today's data.
import tempfile as _tempfile
# ONE TREE, IN A KNOWN ORDER: the holders under `source/` sort before each test's own directory,
# which is made inside it as `zz-…`, so the file under test is in view and the tie-break in
# `captures.held_elsewhere` gives the same answer on every run.
_HERE = pathlib.Path(_tempfile.mkdtemp())
rm.captures.SOURCES, rm.captures.REGISTRY = str(_HERE), str(_HERE / "works.yaml")


def _own_dir():
    return pathlib.Path(_tempfile.mkdtemp(dir=_HERE, prefix="zz-"))


def _held(urls):
    """Register each of `urls` as a work and have another capture hold it."""
    (_HERE / "source" / "webpages").mkdir(parents=True, exist_ok=True)
    (_HERE / "works.yaml").write_text("works:\n" + "".join(
        f"  - id: w{i:05d}\n    anchors: ['web:{u}']\n" for i, u in enumerate(urls, 1)))
    (_HERE / "source" / "webpages" / "other.yaml").write_text("works:\n" + "".join(
        f'  - url: "{u}"\n    chapters: [{{title: 第1話, updated: 2026-08-01}}]\n' for u in urls))


def main(s):
    # The HOST comes from the page fetched, not from the link. Some installs write the feed link
    # relative, and requiring the absolute form made the route decline silently on コミックゼノン
    # and 一迅プラス, whose feed links had been checked by hand.
    called = []

    def fake_get(url, *a, **k):
        called.append(url)
        if "free_only" in url:
            return "<feed></feed>"
        return ('<feed><entry><title>第1話</title><updated>2026-08-03T00:00:00Z</updated>'
                '<link href="/episode/1"/><author><name>作者</name></author></entry></feed>')

    real, rm.get = rm.get, fake_get
    try:
        rows = rm.from_giga('<a href="/atom/series/42">feed</a>', "https://comic-zenon.com/x")
        s.check(any("comic-zenon.com" in u for u in called),
                "a RELATIVE feed link still resolves, using the page's own host")
        s.check(rows, "and the route returns rows rather than declining")

        # A page with no feed link at all yields nothing rather than raising.
        called.clear()
        s.eq(rm.from_giga("<html>no feed</html>", "https://x.jp/y"), [],
             "no feed link means no rows")

        # A page URL that is not a URL cannot supply a host, so the route declines.
        s.eq(rm.from_giga('<a href="/atom/series/42">f</a>', "not a url"), [],
             "an unusable page URL declines rather than guessing a host")
    finally:
        rm.get = real

    # from_generic must reject anything without a date, and trim the label furniture that rendered
    # pages put next to the chapter: "第1話 … 更新日:" was arriving as the title.
    page = ('<script type="application/ld+json">'
            + json.dumps([{"name": "第1話 はじまり 更新日:", "datePublished": "2026-08-03"}])
            + "</script>")
    rows = rm.from_generic(page)
    for r in rows:
        s.check("更新日" not in r["title"], "the date's own label is trimmed off the chapter name")
    s.eq(rm.from_generic("<html></html>"), [], "a page with nothing extractable yields nothing")

    # Where the page names the element holding the chapter's title, try_markup marks the row exact
    # and this route must take it whole rather than cutting it down. The like and comment counts
    # beside a chapter used to end up in its name: 'Episode.3 -1 0 0' on フラコミlike!.
    listed = ('<ul><li><div class="episode-name">Episode.3 -1</div>'
              '<span>14</span><span>0</span><time>2025/12/26</time></li>'
              '<li><div class="episode-name">Episode.3 -2</div>'
              '<span>0</span><span>0</span><time>2026/01/09</time></li></ul>')
    got = [r["title"] for r in rm.from_generic(listed)]
    s.eq(got, ["Episode.3 -1", "Episode.3 -2"],
         "a named title element is taken whole, counts and all trailing furniture left behind")

    # A HOST WITH ITS OWN ADAPTER IS NOT RE-READ HERE, and this adapter asks one list rather than
    # keeping a copy. Its copy said comic.pixiv.net alone, so ニコニコ's meta line reached the
    # build as a chapter called `3話 無料` for お姉さんは女子小学生に興味があります。 beside 竹コミ's
    # 64 real ones. The counter-case is the whole reason this adapter exists: a GigaViewer host is
    # still its to try, because the platform pass is what skipped the work.
    s.check(rm.dedicated.covers("https://manga.nicovideo.jp/comic/31194"),
            "a host with a dedicated adapter is recognised through the shared list")
    s.check(rm.dedicated.covers("https://comic-zenon.com/episode/12207421983944323839") is None,
            "and a GigaViewer host is not, or the residue this adapter reaches goes unread")


    a_one_shot_states_one_date(s)
    a_failed_read_keeps_the_last_one(s)
    a_page_that_does_not_name_the_work_is_not_read(s)


def a_one_shot_states_one_date(s):
    """A work the platform marks 読み切り has one chapter, and its date is that chapter's.

    The extractors want a chapter-shaped label before they keep a date. きら星ポータル's page for
    ツイてるギャルとミエてる陰キャ prints 読み切り and 2026年6月17日 and no 第N話, so the date was
    thrown away and the work reported as having no dated chapter list. Ruled by the project owner
    on 2026-08-10: updated reads as released here.
    """
    page = '<p>読み切り</p><span>2026年6月17日</span>'
    got = rm.from_generic(page)
    s.eq(len(got), 1, "a one-shot page yields its single release")
    s.eq(got[0]["updated"], "2026-06-17", "dated by the one date the page states")
    s.check(got[0].get("oneshot"), "and typed as a one-shot rather than a numbered chapter")

    # NARROW ON PURPOSE, and each of these is why.
    s.eq(rm.from_generic('<span>2026年6月17日</span>'), [],
         "a page that does not say it is a one-shot is not read as one")
    s.eq(rm.from_generic('<p>読み切り</p>'), [],
         "nor one that says so and states no date")
    s.eq(rm.from_generic('<p>読み切り</p><span>2026年6月17日</span><span>2026年5月1日</span>'), [],
         "nor one stating two, which is the page saying something this cannot read")

    # AND A PAGE WITH A CHAPTER LIST NEVER REACHES IT, because the ordinary route answers first.
    listed = ('<div>第1話 A<time datetime="2026-06-01">2026年6月1日</time></div>'
              '<div>第2話 B<time datetime="2026-06-08">2026年6月8日</time></div>'
              '<p>読み切り</p>')
    got2 = rm.from_generic(listed)
    s.check(got2 and not any(g.get("oneshot") for g in got2),
            "a page listing chapters is read as chapters even where the word appears on it")


    # ── A CREDIT THE PAGE LABELS, WHERE THE TITLE STATES NONE ─────────────────────────────────
    #
    # The title rule needs a `|` to anchor on. きら星ポータル writes `作品 / 誌名 - サイト`, so
    # ツイてるギャルとミエてる陰キャ arrived with an empty author while its page says
    # `著者：深水たろー` in an anchor to the site's own author page. WORKS-PLAN section 5b.
    import sys as _s
    _s.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from names import credits as _c
    got = rm.LABELLED_CREDIT.search('<a href="/authors/2000538">\u8457\u8005\uff1a\u6df1\u6c34\u305f\u308d\u30fc</a>')
    s.eq(got.group(1) if got else None, "\u6df1\u6c34\u305f\u308d\u30fc",
         "the label names the field and the name follows it, anchor and all")
    s.check(not rm.LABELLED_CREDIT.search("\u8457\u8005\uff1a"),
            "a label with nothing after it names nobody")
    # THE LABEL DOES NOT VOUCH FOR WHAT FOLLOWS IT. Everything still goes through people_only, so a
    # one-shot title sitting where a name belongs is refused exactly as it is in a page title.
    _m = rm.LABELLED_CREDIT.search("\u8457\u8005\uff1a\u8aad\u5207 \u753b\u5bb6\u306e\u8096\u50cf")
    s.eq(_c.people_only(_m.group(1)) if _m else None, None,
         "a label beside a chapter is still not a person")


    # ── A DATE WITH A CLOCK ON IT IS A TIMESTAMP ─────────────────────────────────────────────
    #
    # THE FAULT A READER FOUND. ヤンジャン+ renders `"2026-08-15 20:56:30"` in its page state, which
    # is when the page was served, and this took it for a publication date: 横槍メンゴ新作読切シリ
    # ーズ was dated 2026-08-10 on the tenth and 2026-08-15 on the fifteenth, so it appeared under
    # 更新 as a new one-shot every day for anyone who had already read it.
    # A PAGE THAT DOES NOT NAME THE WORK IS NOT ITS PAGE. comicブースト's content/01340001 stopped
    # serving Cry for the Moon and returned the site's own page, 読み切り in its navigation.
    site = '<a href="/genre/3">読み切り</a> "2026-10-18 09:00:00" comicブースト'
    s.eq(rm.from_oneshot(site, "Cry for the Moon"), [],
         "a page that does not name the work mints no one-shot for it")
    s.eq(len(rm.from_oneshot(site + " <h1>Cry for the Moon</h1>", "Cry for the Moon")), 1,
         "and the same page naming it does")
    s.check(rm.names("<h1>ツイてるギャルと　ミエてる陰キャ</h1>", "ツイてるギャルとミエてる陰キャ"),
            "the title is matched folded, so a space or a width does not hide it")
    s.check(rm.from_oneshot('読み切りを読む "2026-06-17 20:56:30"')[0].get("read"),
            "a one-shot dated the day it was read says so, so it is never shown as published that day")
    s.check(not rm.from_oneshot('読み切りを読む 2026年6月17日')[0].get("read"),
            "and one dated by its page does not")
    s.eq(rm.from_oneshot('読み切り "2023-01-25 00:00:00"')[0]["updated"], "2023-01-25",
         "midnight on the dot is a date written as a timestamp, and is the one-shot's date")
    s.eq(rm.from_oneshot('読み切り "2023-01-25 00:00:00" "2026-10-18 09:12:40"')[0]["updated"],
         "2023-01-25", "beside a served-at stamp, which is still refused")
    page = ('<h1>セカンドバレンタイン</h1> 読み切り <time class="x">2025/02/17</time>'
            ' {"campaign":"10/19まで","lastUpdatedAt":"2026/10/19"}')
    s.eq(rm.from_oneshot(page, "セカンドバレンタイン"),
         [{"title": "読み切り", "updated": "2025-02-17", "oneshot": True}],
         "a single date the page marks up as a time wins over another title's date beside it")
    s.eq(rm.from_oneshot('読み切りを読む 2026年6月17日'),
         [{"title": "読み切り", "updated": "2026-06-17", "oneshot": True}],
         "a date a platform prints beside the button is the one-shot's date")
    s.eq(rm.from_oneshot('読み切りを読む "2026-06-17 20:56:30"')[0]["updated"], rm.TODAY,
         "and a date carrying hours and minutes is a machine stamp, so the day we read it is what "
         "there is")

    # THE DAY IS MATCHED WHOLE OR NOT AT ALL. Without that the engine backs off the refused
    # timestamp and takes `2026-08-1`, which normalises to the first of the month: a wrong date
    # instead of no date, which is worse than the fault it was fixing.
    s.eq(rm.from_oneshot('読み切り "2026-08-15 20:56:30"')[0]["updated"], rm.TODAY,
         "a refused timestamp yields no date rather than a truncated day")
    s.eq(rm.from_oneshot('読み切り 2026年6月17日 のほか "2026-08-15 20:56:30" とある'),
         [{"title": "読み切り", "updated": "2026-06-17", "oneshot": True}],
         "a page carrying both is read for the date and not for the stamp")

    # THE WORK SURVIVES A PAGE THAT STATES NO DATE, which is the half that took a run down when it
    # did not: refusing the stamp removed the only chapter, the work left the catalogue, and a
    # curated title then named nothing. `build.py` holds a guessed date at first sighting.
    #
    # ── A PLATFORM THAT SERVES ITS CHAPTER LIST FROM AN API ──────────────────────────────────
    #
    # ヤンジャン+ renders a Nuxt shell and fetches the list a reader sees from `webapi.ynjn.jp`, so
    # every route that reads markup found nothing and the work fell through to the one-shot
    # heuristic: 横槍メンゴ新作読切シリーズ shipped as a single untitled 読み切り while the platform
    # lists Vol.1 and Vol.2, both free. The project owner had read both.
    api = ('{"data":{"all_count":2,"episodes":['
           '{"cost":0,"id":296537,"name":" Vol.1","reading_condition":"EPISODE_READ_CONDITION_FREE"},'
           '{"cost":330,"id":309195,"name":" Vol.2","reading_condition":"EPISODE_READ_CONDITION_PAY"}'
           ']},"is_success":true}')
    got = rm.from_ynjn("https://ynjn.jp/title/30352", lambda _u: api)
    s.eq([e["title"] for e in got], ["Vol.1", "Vol.2"],
         "the platform's own list, with the space it pads each name with taken off")
    s.eq([e["access_modes"] for e in got], [["free"], ["purchase"]],
         "and what it costs to open each, which no pattern in the page states")

    # NO DATE IS INVENTED. The API states none, so the row carries the day it was read and
    # `build.py` holds that at first sighting rather than letting it walk with the calendar.
    s.eq({e["updated"] for e in got}, {rm.TODAY}, "a chapter with no stated date is dated today")
    s.check(all(e.get("read") for e in got), "and marked as dated by the reading, not by the page")

    s.eq(rm.from_ynjn("https://comic-days.com/episode/1", lambda _u: api), [],
         "another platform's address is not this platform's list")
    s.eq(rm.from_ynjn("https://ynjn.jp/title/30352", lambda _u: "not json"), [],
         "and an answer this cannot read is no chapter list rather than a guess")

    # AND THE GUARDS THAT WERE ALREADY THERE. Two dates mean the page is saying something this
    # cannot read, and a page that never calls itself a one-shot is not one.
    s.eq(rm.from_oneshot('読み切り 2026年6月17日 と 2026年7月1日'), [],
         "two dates are a page this may not read")
    s.eq(rm.from_oneshot('第1話 2026年6月17日'), [], "and a page with no 読み切り on it is not one")


def a_failed_read_keeps_the_last_one(s):
    # バトル・ウィッチーズ left the corpus on 2026-11-20 because one render of 新都社's page came
    # back empty and the writer kept only what the run reached. A target that fails is written
    # back as it was last read. A work no longer targeted is kept too, unless another capture
    # holds the same work (PERSISTENCE-PLAN step 3).
    import tempfile
    import yaml
    d = _own_dir()
    (d / "remaining.yaml").write_text("\n".join([
        "source: webpages", "platform: remaining", "retrieved: 2026-11-19", "works:",
        '  - work_title: "失敗する作品"', '    url: "http://x.jp/fails"', '    platform_name: "新都社"',
        '    route: "rendered"', "    named: true", "    chapter_count: 1", "    chapters:",
        '      - title: "第17話"', "        updated: 2026-08-13", "        date_basis: rendered",
        '  - work_title: "外れた作品"', '    url: "http://x.jp/dropped"', '    route: "markup"',
        "    named: true", "    chapter_count: 1", "    chapters:",
        '      - title: "第1話"', "        updated: 2026-08-01", "        date_basis: read", ""]))
    got = rm.carried(d / "remaining.yaml", ["http://x.jp/fails"])
    s.eq([r["work_title"] for r in got], ["失敗する作品"], "only a target that failed this run is carried")
    s.eq(got[0]["read"], "2026-11-19", "and it keeps the day it was read, not the new file's")
    s.eq(got[0]["platform"], "新都社", "with the platform it was read under")
    (d / "gigaviewer").mkdir(parents=True)
    (d / "works.yaml").write_text("works:\n  - id: w00001\n    anchors: ['web:http://x.jp/dropped']"
                                  "\n  - id: w00002\n    anchors: ['web:http://x.jp/fails']\n")

    def kept(done):
        # THE FILE UNDER TEST IS INSIDE THE TREE SEARCHED, its own rows in view (R36).
        return [r["work_title"] for r in rm.carried(d / "remaining.yaml", ["http://x.jp/fails"],
                                                    done=done, root=d,
                                                    registry=d / "works.yaml")]
    s.eq(kept(set()), ["失敗する作品", "外れた作品"],
         "a work that left the target list is kept while no other capture holds it")
    s.eq(kept({"http://x.jp/dropped"}), ["失敗する作品"], "a work this run read is the run's to write")
    (d / "gigaviewer" / "bylines.yaml").write_text(
        'works:\n  - url: "http://x.jp/dropped"\n    author: "誰か"\n')
    s.eq(kept(set()), ["失敗する作品", "外れた作品"],
         "a file that names the work and holds none of its chapters does not hold it")
    (d / "nicovideo").mkdir()
    (d / "nicovideo" / "works.yaml").write_text(
        'works:\n  - url: "http://x.jp/dropped"\n    chapters: [{title: 第1話}]\n')
    s.eq(kept(set()), ["失敗する作品", "外れた作品"],
         "nor does a file rebuilt each run with nothing carried")
    (d / "gigaviewer" / "other.yaml").write_text(
        'works:\n  - url: "http://x.jp/dropped"\n    chapters: [{title: 第1話}]\n')
    s.eq(kept(set()), ["失敗する作品"], "and let go once another capture holds its chapters")
    got = rm.carried(d / "remaining.yaml", ["http://x.jp/dropped"])
    s.check(got[0]["episodes"][0].get("read") is True,
            "a chapter dated by the reading stays marked as one")
    s.eq(rm.carried(d / "absent.yaml", ["http://x.jp/fails"]), [], "no file means nothing to carry")
    (d / "unmarked.yaml").write_text((d / "remaining.yaml").read_text().replace("    named: true\n", ""))
    got = rm.carried(d / "unmarked.yaml", ["http://x.jp/fails"])
    s.eq([(r["work_title"], r.get("named")) for r in got], [("失敗する作品", None)],
         "a row read off a page without asking it for the work's name is carried, unmarked, so a "
         "person decides whether it was the work's page (REQUIREMENTS §4)")

    # THROUGH THE WRITER: a run where every page fails still holds the failed target, and says when.
    (d / "targets.yaml").write_text('works:\n  - title: "失敗する作品"\n    url: "http://x.jp/fails"\n')
    real = rm.fetch, rm.render, sys.argv
    rm.fetch, rm.render = (lambda u: ("", u)), (lambda *a, **k: None)
    sys.argv = ["releases.py", "--works", str(d / "targets.yaml"), "--out", str(d),
                "--cache", str(d / "cache"), "--retrieved", "2026-11-21"]
    try:
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            rm.main()
    finally:
        rm.fetch, rm.render, sys.argv = real
    doc = yaml.safe_load((d / "remaining.yaml").read_text())
    s.eq([w["work_title"] for w in doc["works"]], ["失敗する作品", "外れた作品"],
         "the failed target is written back, and so is the untargeted work no other capture holds")
    _held(["http://x.jp/dropped"])
    (d / "remaining.yaml").write_text(yaml.safe_dump(dict(doc, works=[
        dict(w, chapters=w["chapters"]) for w in doc["works"]]), allow_unicode=True))
    sys.argv = ["releases.py", "--works", str(d / "targets.yaml"), "--out", str(d),
                "--cache", str(d / "cache"), "--retrieved", "2026-11-21"]
    rm.fetch, rm.render = (lambda u: ("", u)), (lambda *a, **k: None)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rm.main()
    finally:
        rm.fetch, rm.render, sys.argv = real
        _held([])
    doc = yaml.safe_load((d / "remaining.yaml").read_text())
    s.eq([w["work_title"] for w in doc["works"]], ["失敗する作品"],
         "and the untargeted work is let go once another capture holds the same work")
    w = doc["works"][0]
    s.eq((str(w.get("read")), str(doc["retrieved"])), ("2026-11-19", "2026-11-21"),
         "under its own read date beside the file's new one")
    s.eq([(c["title"], c["date_basis"]) for c in w["chapters"]], [("第17話", "rendered")],
         "with its chapters and their date basis unchanged")



#: マンガワン's front page as 宙-CHUU-'s address rendered it on 2026-12-02, reduced to the three
#: texts the generic extractor joined: another work's latest episode from one widget, the news
#: heading, and the date of the ranking post below it. The whole page is 1.2 MB and every block
#: that holds both ends of this carries the site's asset paths, so it is not a fixture.
FRONT_PAGE = ("<div><p>姫奈in取調室withいちか</p><p>第91話</p></div><p><span>マンガワンからの</span>"
              "<span>お知らせ</span></p><h2>2026年11月応援ランキング</h2><p>2026.12.01</p>")


def a_page_that_does_not_name_the_work_is_not_read(s):
    # 宙-CHUU- showed a new chapter every month from 2026-11: 裏サンデー closed, its address went on
    # to マンガワン's front page, and the render read the page's news list as the work's chapters.
    import contextlib, io, tempfile
    import yaml
    s.eq(rm.from_generic(FRONT_PAGE, "宙-CHUU-"),
         [{"title": "第91話 マンガワンからの お知らせ", "updated": "2026-12-01"}],
         "the front page yields the chapter that was published, so the extractor alone cannot tell")

    ura = "https://urasunday.com/title/2087"
    s.check(rm.sent_to_a_front_page(ura, "https://manga-one.com/?from_redirect=true"),
            "a work's address that ends at another site's front page is gone")
    s.check(rm.sent_to_a_front_page(ura, "https://urasunday.com/"), "and at its own site's")
    s.eq(rm.sent_to_a_front_page("https://urasunday.com/title/26962",
                                 "https://manga-one.com/viewer/290902"), None,
         "a work's address that moved to the work's own page is not")
    s.eq(rm.sent_to_a_front_page(ura, ura), None, "nor one that did not move")
    s.eq(rm.sent_to_a_front_page("https://neetsha.jp/", "https://neetsha.jp/"), None,
         "nor a front page asked for as one")

    d = _own_dir()
    old = ["source: webpages", "platform: remaining", "retrieved: 2026-12-01", "works:"]
    # 宙-CHUU-'s last reading is the one that shipped, made before pages were asked for the work's
    # name, so it carries no mark; the other two were read as their works' own pages.
    for t, u, named in (("宙-CHUU-", ura, []), ("断られた作品", "http://x.jp/refused", ["    named: true"]),
                        ("消えた作品", "http://x.jp/gone", ["    named: true"])):
        old += [f'  - work_title: "{t}"', f'    url: "{u}"', '    route: "rendered"', *named,
                "    chapter_count: 1", "    chapters:", '      - title: "第1話"',
                "        updated: 2026-08-01", "        date_basis: rendered"]
    (d / "remaining.yaml").write_text("\n".join(old + [""]))
    targets = [("宙-CHUU-", ura), ("断られた作品", "http://x.jp/refused"),
               ("消えた作品", "http://x.jp/gone"), ("名のある作品", "http://x.jp/named")]
    (d / "targets.yaml").write_text("works:\n" + "".join(
        f'  - title: "{t}"\n    url: "{u}"\n' for t, u in targets))
    fetched = {ura: (FRONT_PAGE, "https://manga-one.com/?from_redirect=true")}
    # The refused page links the site's root as its canonical address, as ガンガンONLINE's drawn
    # work pages do: that link says nothing about the work, so the page stays a refusal.
    drawn = {"http://x.jp/refused": '<link rel="canonical" href="http://x.jp/">' + FRONT_PAGE,
             "http://x.jp/gone": "<p>お探しのページは見つかりませんでした</p>" + FRONT_PAGE,
             "http://x.jp/named": "<h1>名のある作品</h1>" + FRONT_PAGE}
    for u in ("http://x.jp/refused", "http://x.jp/gone"):
        f = rm.render_file(u, d / "cache")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(drawn[u])
    real = rm.fetch, rm.render, sys.argv
    rm.fetch = lambda u: fetched.get(u, ("", u))
    rm.render = lambda u, c: drawn.get(u, "")
    sys.argv = ["releases.py", "--works", str(d / "targets.yaml"), "--out", str(d),
                "--cache", str(d / "cache"), "--retrieved", "2026-12-02"]
    try:
        with contextlib.redirect_stdout(io.StringIO()) as said:
            rm.main()
    finally:
        rm.fetch, rm.render, sys.argv = real
    doc = yaml.safe_load((d / "remaining.yaml").read_text())
    got = {w["work_title"]: w for w in doc["works"]}
    s.eq([(c["title"], got.get("宙-CHUU-", {}).get("named")) for c in
          got.get("宙-CHUU-", {}).get("chapters") or []], [("第1話", None)],
         "a page that does not name the work is not read; its last reading, never checked for the "
         "work's name, is kept unmarked for a person to judge")
    s.eq([(c["title"], str(c["updated"])) for c in got.get("消えた作品", {}).get("chapters") or []],
         [("第1話", "2026-08-01")],
         "a page saying the work is gone is one sighting, which a maintenance page also gives, so "
         "the work keeps its last reading as it would at the render route")
    s.eq([(c["title"], str(c["updated"])) for c in got.get("断られた作品", {}).get("chapters") or []],
         [("第1話", "2026-08-01")],
         "a page that names nothing and says nothing of why is a refusal, so the last reading stays")
    s.eq(got.get("断られた作品", {}).get("named"), True, "and keeps the mark it was read with")
    s.eq(got.get("名のある作品", {}).get("named"), True,
         "a page that names the work is read, and the row says the page named it")
    s.eq([rm.render_file(u, d / "cache").exists() for u in ("http://x.jp/refused", "http://x.jp/gone")],
         [False, False], "a cached render that named nothing is dropped so the next run asks again")
    s.check("manga-one.com/?from_redirect=true" in said.getvalue(),
            "the run says where the address went")

    # A RUN THAT READS NOTHING STILL REWRITES THE FILE. Only 宙-CHUU- is asked, and the two works
    # no longer targeted are held by another capture, so their rows leave and 宙-CHUU-'s unread
    # row stays.
    _held(["http://x.jp/refused", "http://x.jp/gone"])
    (d / "targets.yaml").write_text(f'works:\n  - title: "宙-CHUU-"\n    url: "{ura}"\n')
    (d / "remaining.yaml").write_text("\n".join(old + [""]))
    rm.fetch = lambda u: fetched.get(u, ("", u))
    rm.render = lambda u, c: drawn.get(u, "")
    sys.argv = ["releases.py", "--works", str(d / "targets.yaml"), "--out", str(d),
                "--cache", str(d / "cache"), "--retrieved", "2026-12-02"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rm.main()
    finally:
        rm.fetch, rm.render, sys.argv = real
    s.eq([w["work_title"] for w in yaml.safe_load((d / "remaining.yaml").read_text())["works"]],
         ["宙-CHUU-"], "a run that reached nothing rewrites the file without the rows it let go")
    _held([ura, "http://x.jp/refused", "http://x.jp/gone"])

    # AND A RUN WITH NO ROW TO WRITE AT ALL still rewrites the file. Its one target is new, so there
    # is no old reading to carry, and every row the file held is for a work no longer asked.
    (d / "targets.yaml").write_text('works:\n  - title: "新しい作品"\n    url: "http://x.jp/new"\n')
    (d / "remaining.yaml").write_text("\n".join(old + [""]))
    rm.fetch = lambda u: ("", u)
    rm.render = lambda u, c: ""
    sys.argv = ["releases.py", "--works", str(d / "targets.yaml"), "--out", str(d),
                "--cache", str(d / "cache"), "--retrieved", "2026-12-02"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rm.main()
    finally:
        rm.fetch, rm.render, sys.argv = real
    s.eq(yaml.safe_load((d / "remaining.yaml").read_text())["works"], [],
         "a run that reached nothing and carried nothing writes the file empty")
    _held([])

    # BUT A SHELL POINTING AT THE FRONT PAGE IS NOT A STATEMENT. A single-page app's first
    # response links the site's root before it draws; with the render come back empty that shell
    # is all there is, and the work's last reading stays.
    (d / "targets.yaml").write_text('works:\n  - title: "消えた作品"\n    url: "http://x.jp/gone"\n')
    (d / "remaining.yaml").write_text("\n".join(old + [""]))
    rm.fetch = lambda u: ('<title>SPA</title><link rel="canonical" href="http://x.jp/">', u)
    rm.render = lambda u, c: ""
    sys.argv = ["releases.py", "--works", str(d / "targets.yaml"), "--out", str(d),
                "--cache", str(d / "cache"), "--retrieved", "2026-12-02"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rm.main()
    finally:
        rm.fetch, rm.render, sys.argv = real
    s.eq([w["work_title"] for w in yaml.safe_load((d / "remaining.yaml").read_text())["works"]],
         ["宙-CHUU-", "断られた作品", "消えた作品"],
         "a page shell linking the front page keeps the work's last reading, beside the works no "
         "longer asked about that no other capture holds")

    # A REFUSAL WITH NOTHING ON IT IS ASKED AGAIN. Its cached render is dropped as one with
    # chapters is, or the next run reads the copy for the rest of its week.
    shell = '<title>お待ちください</title>' + "<p>x</p>" * 400
    copy = rm.render_file("http://x.jp/gone", d / "cache")
    copy.write_text(shell)
    rm.fetch = lambda u: ("", u)
    rm.render = lambda u, c: shell
    sys.argv = ["releases.py", "--works", str(d / "targets.yaml"), "--out", str(d),
                "--cache", str(d / "cache"), "--retrieved", "2026-12-02"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rm.main()
    finally:
        rm.fetch, rm.render, sys.argv = real
    s.check(not copy.exists(), "a rendered refusal with no chapters on it drops its cached copy")

    # AND A RUN ASKED ABOUT NOTHING leaves the file as it was: an empty list is a failure upstream.
    (d / "targets.yaml").write_text("works: []\n")
    (d / "remaining.yaml").write_text("\n".join(old + [""]))
    sys.argv = ["releases.py", "--works", str(d / "targets.yaml"), "--out", str(d),
                "--cache", str(d / "cache"), "--retrieved", "2026-12-02"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rm.main()
    finally:
        sys.argv = real[2]
    s.eq(len(yaml.safe_load((d / "remaining.yaml").read_text())["works"]), 3,
         "and a run with no targets keeps every row the file held")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "remaining.releases"))
