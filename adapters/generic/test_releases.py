#!/usr/bin/env python3
"""generic/releases.py: chapter labels dug out of scraped text runs.

COVERS = ['adapters/generic/releases.py']
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit
import releases as gr

# THE CHECK LEDGER IS THE TEST'S OWN. A run of `main` records what each address answered, and the
# checkout's data/state/checks.yaml is not a test's to write.
import tempfile as _tempfile
gr.checkstate.STORE = pathlib.Path(_tempfile.mkdtemp()) / "checks.yaml"

# Quoted from https://manga-park.com/title/91107, two chapters, with the thumbnail and tracking
# attributes dropped. The like count and the comment count are <span>s of their own in info-footer,
# and the chapter's name has an element of its own in info-body. Flattening the <li> ran the three
# together, which is how 男装メイドは尽くしたい's chapters were stored as '3話① 26 8'.
MANGA_PARK = """
<ul class="chapter-list">
  <li data-url="/chapter/737190" data-chapter-id="737190" data-chapter-name="4">
    <div class="chapter-container pointer">
      <div class="info">
        <div class="info-body">
          <p class="chapterTitle txtColorSubjectSP" data-truncation="2">3話①</p>
        </div>
        <div class="info-footer">
          <div class="flex"><div class="right"><span class="txtColorSubjectSP">26</span></div></div>
          <div class="flex"><div class="right"><span class="txtColorSubjectSP">8</span></div></div>
          <div class="date"><span class="txtColorSubjectSP">2025/6/19</span></div>
        </div>
      </div>
    </div>
  </li>
  <li data-url="/chapter/742001" data-chapter-id="742001" data-chapter-name="7">
    <div class="chapter-container pointer">
      <div class="info">
        <div class="info-body">
          <p class="chapterTitle txtColorSubjectSP" data-truncation="2">4話②＜完＞</p>
        </div>
        <div class="info-footer">
          <div class="flex"><div class="right"><span class="txtColorSubjectSP">23</span></div></div>
          <div class="flex"><div class="right"><span class="txtColorSubjectSP">24</span></div></div>
          <div class="date"><span class="txtColorSubjectSP">2025/7/10</span></div>
        </div>
      </div>
    </div>
  </li>
</ul>
"""

# Quoted from https://firecross.jp/ebook/series/541. Two things go wrong on a flat reading: the
# counts again, and the <li> that try_markup splits on sits INSIDE the episode rather than round
# it, so a block begins in the middle of the previous episode and its 無料 button arrives as the
# next chapter's prefix. The name has an element of its own, so neither survives reading the node.
FIRECROSS = """
<div class="ebookSeries_episodeList">
  <div js-shop-item class="shop-item--episode" id="ep12220" data-id="12220">
    <div class="shop-item-info">
      <span class="shop-item-info-name">第0話</span>
      <div class="shop-item-info-meta">
        <span class="shop-item-info-release">公開：2024/4/15</span>
      </div>
      <div class="shop-item-info-footer">
        <div class="commentCountSet">
          <p class="countValue"><span>32</span></p>
          <p class="countValue"><span>1</span></p>
        </div>
        <ul class="shop-item-btnset"><li class="shop-item-btn">無料</li></ul>
      </div>
    </div>
  </div>
  <div js-shop-item class="shop-item--episode" id="ep12221" data-id="12221">
    <div class="shop-item-info">
      <span class="shop-item-info-name">第1話</span>
      <div class="shop-item-info-meta">
        <span class="shop-item-info-release">公開：2024/4/29</span>
      </div>
      <div class="shop-item-info-footer">
        <div class="commentCountSet">
          <p class="countValue"><span>33</span></p>
          <p class="countValue"><span>0</span></p>
        </div>
        <ul class="shop-item-btnset"><li class="shop-item-btn">50</li></ul>
      </div>
    </div>
  </div>
</div>
"""

# The counter-case, in the two shapes the fix has to survive. A chapter whose name ENDS in a number
# is ordinary. pixivコミック numbers its chapters EPISODE 01 to EPISODE 30, and any rule that
# removes trailing digits from an assembled title destroys it. The number is cut as a text NODE
# instead, which cannot touch this one: 'EPISODE 30' is one node and the count is another.
# The first item names its title element, the second does not, so both paths are covered.
TRAILING_NUMBER = """
<ul>
  <li><div class="episode-name">EPISODE 30</div>
      <span class="like">12</span><time>2026/01/05</time></li>
  <li><div class="ep-body">EPISODE 29</div>
      <span class="like">7</span><time>2025/12/22</time></li>
</ul>
"""


def titles(html):
    return [e["title"] for e in gr.episodes(html, "markup")]


def main(s):
    _through_net(s)
    a_page_that_does_not_name_the_work_is_not_read(s)
    each_answer_is_recorded_for_what_it_is(s)
    # Leading and trailing space goes; internal runs are left, because a chapter label's own
    # spacing is content and the caller collapses it where it needs to.
    s.eq(gr.clean("  a  b  "), "a  b", "surrounding whitespace is stripped, internal is kept")
    s.eq(gr.clean("ＹＵＲＩ"), "YURI", "width is normalised")
    s.eq(gr.clean(None), "", "None cleans to empty rather than raising")
    # The invisible characters that broke comparisons elsewhere in this codebase.
    s.eq(gr.clean("百​合"), "百合", "a zero-width space is removed")

    # A row with no date is not a release, whatever else it carries. §6: a guessed date is worse
    # than none, because it reorders the feed and nothing downstream can tell it was invented.
    rows = gr.episodes("", "markup")
    s.eq(rows, [], "an empty page yields nothing")

    # AN ACCESS BADGE IS THE ACCESS, NOT THE NAME. webアクション prints 無料 in front of each free
    # episode, and the label carried it while the row said nothing about access.
    page = ('<ul><li class="ep"><a>無料 第12話(1) 前編</a><span>2026/10/11</span></li>'
            '<li class="ep"><a>第11話 後編</a><span>2026/09/27</span></li></ul>')
    got = gr.episodes(page, "markup")
    s.eq([(e["title"], e.get("access_modes")) for e in got],
         [("第12話(1) 前編", ["free"]), ("第11話 後編", None)],
         "a leading 無料 becomes the access state and leaves the label")

    # CHAPTERISH is what decides whether a scraped string is a chapter label at all. It has to
    # accept the numbering styles publishers actually use, or a platform comes back with a
    # fraction of its chapters.
    s.check(gr.CHAPTERISH.search("第1話"), "第N話 is a chapter label")
    s.check(gr.CHAPTERISH.search("第12話"), "so is a multi-digit one")
    s.check(gr.CHAPTERISH.search("１２話"), "and a full-width one")
    s.check(not gr.CHAPTERISH.search("お知らせ"), "an announcement is not a chapter label")

    # THE BUG. 193 stored chapter names ended in the like and comment counts printed beside them,
    # and a reader saw those as part of the chapter's name.
    mp = titles(MANGA_PARK)
    s.eq(mp, ["3話①", "4話②＜完＞"], "マンガPark's chapter names come back without the counts")
    for t in mp:
        s.check("26" not in t and " 8" not in t, f"no counter is left in {t!r}")

    fc = titles(FIRECROSS)
    s.eq(fc, ["第0話", "第1話"], "ファイアCROSS's names come back without counts, price or date")
    for t in fc:
        s.check("無料" not in t and "公開" not in t,
                f"the neighbouring episode's button is not part of {t!r}")

    # THE COUNTER-CASE, which is why the counts are cut as nodes rather than as trailing digits.
    s.eq(titles(TRAILING_NUMBER), ["EPISODE 30", "EPISODE 29"],
         "a chapter whose name ends in a number keeps it, however the page names its title element")

    # A title element the page did NOT name is left to the flat reading, which is what keeps
    # ダ・ヴィンチニュース's headings whole. Its chapter number sits in a badge and its title in an
    # <h2> wrapped round an <a>, so there is no single node to read and the run of text is the
    # best available answer.
    ddnavi = ('<li class="archives-list__item"><a href="/article/d1385572/a/">'
              '<span class="badge-number">第1回</span></a><div class="archives-list__info">'
              '<h2 class="archives-list__title"><a href="/article/d1385572/a/">'
              'ギャルが乙女ゲームの“モブキャラ”に転生！</a></h2>'
              '<p class="archives-list__date">2024/9/7</p></div></li>')
    s.check(any("ギャル" in t for t in titles(ddnavi)),
            "a heading the page did not mark as one node keeps its subtitle")


def _through_net(s):
    """A refused host is reported as refused, and the fetch goes through net.py."""
    line, refuses = gr.report("ファイアCROSS", [], 0, 3, held=True)
    s.check(refuses and "refused every page" in line,
            "a host we hold a file from that refused every page fails the command, by name")
    line, refuses = gr.report("新都社", [], 0, 1, held=False)
    s.check(not refuses and "refused every page" in line,
            "one that never gave us a file is printed and does not fail it")
    line, refuses = gr.report("新都社", [], 0, 0)
    s.check(not refuses and "nothing parsed (0 failed, 0 refused)" in line,
            "a host that answered with nothing readable is not a refusal")
    s.check(not gr.report("X", [], 2, 1)[1],
            "nor is one where some pages failed some other way, which says less")
    line, refuses = gr.report("裏サンデー", [{"w": 1}], 0, 1)
    s.check(not refuses and "1 refused" in line, "a host that answered some pages still counts")

    real = gr.net.fetch
    try:
        gr.net.fetch = lambda url, cache, max_age_days=1: gr.net.Result(
            None, 202, url, None, False, "challenge: AWS WAF challenge", "firecross.jp")
        s.raises(gr.net.Refused, lambda: gr.fetch("https://firecross.jp/ebook/series/541", None),
                 "a challenge raises instead of reading as an empty page")
        gr.net.fetch = lambda url, cache, max_age_days=1: gr.net.Result(
            None, 404, url, None, False, "HTTP 404", "firecross.jp")
        s.eq(gr.fetch("https://firecross.jp/ebook/series/9", None), None,
             "and a 404 comes back as nothing there")
    finally:
        gr.net.fetch = real



def each_answer_is_recorded_for_what_it_is(s):
    """A 404 is the platform's word, a 403 a refusal of us, and a 503 says nothing (step 4)."""
    import contextlib, io, tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "extract.yaml").write_text("platforms:\n  - platform: 答え\n    host: y.jp\n"
                                    "    strategy: pairs\n")
    urls = {t: f"https://y.jp/title/{i}" for i, t in enumerate(("無い", "断る", "落ちた"))}
    (d / "works.yaml").write_text("candidates:\n" + "".join(
        f'  - title: "{t}"\n    url: "{u}"\n' for t, u in urls.items()))
    statuses = {urls["断る"]: 403, urls["落ちた"]: 503}

    def fetch(url, cache, **k):
        if url in statuses:
            raise gr.net.Refused(f"y.jp refused {url}", status=statuses[url])
        return None                     # the host answered 404: nothing at this address
    real = gr.fetch, sys.argv
    gr.fetch = fetch
    sys.argv = ["releases.py", "--works", str(d / "works.yaml"), "--extract", str(d / "extract.yaml"),
                "--out", str(d), "--cache", str(d / "cache"), "--retrieved", "2026-12-02",
                "--checks", str(d / "checks.yaml")]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                gr.main()
            except SystemExit:
                pass
    finally:
        gr.fetch, sys.argv = real
    led = gr.checkstate.load(d / "checks.yaml")
    s.eq({t: (led.get(f"答え|{t}") or {}).get("result") for t in urls},
         {"無い": "missing", "断る": "blocked", "落ちた": "error"},
         "a 404 is recorded as the platform saying the work is not there, a 403 as a refusal, and a "
         "503 as a fault")
    s.eq(gr.checkstate.standing(led.get("答え|落ちた")), (None, None),
         "and a server fault is no refusal of us, so it says nothing about the source")
    s.eq(gr.checkstate.standing(led.get("答え|断る")), ("refused", "2026-12-02"),
         "while a 403 is a refusal from its first night")

    # A RENDER THAT CAME BACK EMPTY is a browser that timed out or is missing, not a page.
    (d / "extract.yaml").write_text("platforms:\n  - platform: 描く\n    host: z.jp\n"
                                    "    strategy: rendered\n")
    (d / "works.yaml").write_text('candidates:\n  - title: "空"\n    url: "https://z.jp/t/1"\n')
    real = gr.render_page, sys.argv
    gr.render_page = lambda url, cache: ""
    sys.argv = ["releases.py", "--works", str(d / "works.yaml"), "--extract", str(d / "extract.yaml"),
                "--out", str(d), "--cache", str(d / "cache"), "--retrieved", "2026-12-02",
                "--checks", str(d / "checks.yaml")]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                gr.main()
            except SystemExit:
                pass
    finally:
        gr.render_page, sys.argv = real
    row = gr.checkstate.load(d / "checks.yaml").get("描く|空") or {}
    s.eq((row.get("result"), gr.checkstate.standing(row)), ("error", (None, None)),
         "an empty render is recorded as a fault, which says nothing about the source")


def a_page_that_does_not_name_the_work_is_not_read(s):
    # 裏サンデー forwards to マンガワン by number, and a work マンガワン does not carry lands on the
    # front page. Read as 宙-CHUU-'s page it gave a chapter a month; read here it would do the same.
    import contextlib, io, os, tempfile
    import yaml
    from remaining import test_releases as _rt
    front = _rt.FRONT_PAGE
    s.check(gr.episodes(front, "pairs"), "the front page holds a dated chapter by this extractor too")
    s.check(gr.episodes("<h1>名のある作品</h1>" + MANGA_PARK, "pairs"), "and a work's page holds its own")
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "extract.yaml").write_text("platforms:\n  - platform: 試し\n    host: x.jp\n"
                                    "    strategy: pairs\n")
    urls = {t: f"https://x.jp/title/{i}" for i, t in
            enumerate(("名のある作品", "断られた作品", "消えた作品", "宙-CHUU-", "両方"))}
    (d / "works.yaml").write_text("candidates:\n" + "".join(
        f'  - title: "{t}"\n    url: "{u}"\n' for t, u in urls.items()))
    (d / "generic-x-jp.yaml").write_text("retrieved: 2026-11-30\nworks:\n" + "".join(
        f'  - work_title: "{t}"\n    url: "{urls[t]}"\n    chapters:\n'
        f'      - title: "第1話"\n        updated: 2026-08-01\n'
        for t in ("断られた作品", "消えた作品")))
    # THE PAGES THAT NAME NOTHING CARRY TWO DATED CHAPTERS, which this adapter's minimum would
    # write: another work's list (manga-park's, with no title of ours on it), so only the name
    # check stands between them and the capture.
    s.eq(len(gr.episodes(MANGA_PARK, "pairs")), 2, "another work's page holds enough to be written")
    other = MANGA_PARK + front
    pages = {urls["名のある作品"]: "<h1>名のある作品</h1>" + MANGA_PARK,
             urls["断られた作品"]: '<link rel="canonical" href="https://x.jp/">' + other,
             urls["消えた作品"]: "<p>お探しのページは見つかりませんでした</p>" + other,
             urls["宙-CHUU-"]: other,
             urls["両方"]: "<p>403 Forbidden</p><p>ページが見つかりません</p>" + other}
    real = gr.fetch, sys.argv
    gr.fetch = lambda url, cache, **k: pages[url]
    sys.argv = ["releases.py", "--works", str(d / "works.yaml"), "--extract", str(d / "extract.yaml"),
                "--out", str(d), "--cache", str(d / "cache"), "--retrieved", "2026-12-02"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            gr.main()
    finally:
        gr.fetch, sys.argv = real
    got = {w["work_title"]: w for w in yaml.safe_load((d / "generic-x-jp.yaml").read_text())["works"]}
    s.eq(sorted(got), ["名のある作品", "断られた作品", "消えた作品"],
         "a page naming the work is read, one naming nothing keeps its last answer, even one saying "
         "the work is gone, which one night's maintenance page says too, and a front page read for "
         "a work with no reading of its own leaves no row")
    s.eq([[str(c["updated"]) for c in got[t]["chapters"]] for t in ("断られた作品", "消えた作品")],
         [["2026-08-01"], ["2026-08-01"]],
         "and the kept answer is the last reading, not the page that named nothing")
    led = gr.checkstate.load(gr.checkstate.STORE)
    s.eq([(led.get(f"試し|{t}") or {}).get("result") for t in ("名のある作品", "断られた作品", "消えた作品")],
         ["ok", "error", "missing"],
         "each address's answer is recorded: read, the platform saying it is gone, and a served "
         "page that names nothing and says why nothing, which is a fault and not a refusal of us "
         "(PERSISTENCE-PLAN step 4)")
    s.eq(gr.checkstate.standing(led.get("試し|断られた作品")), (None, None),
         "so a fetched page whose only hint is a canonical link to the root reads as nothing")
    s.eq([(led.get(f"試し|{t}") or {}).get("note") for t in ("断られた作品", "消えた作品")],
         ["fetched; the page does not name this work and says nothing of why",
          "fetched; the platform's page says this address leads nowhere"],
         "and each row's reason is its own result's, not the shared rule's it replaced")
    s.eq(((led.get("試し|両方") or {}).get("result"),
          gr.why_not_named("<p>403 Forbidden</p><p>ページが見つかりません</p>", "https://x.jp/a")[0]),
         ("blocked", "blocked"),
         "a fetched page carrying both a refusal and a not-there reads as a refusal, as the render "
         "route reads it")
    s.eq(gr.checkstate.standing(led.get("試し|消えた作品")), (None, None),
         "and one night of the platform saying so does not withdraw the work")

    # A RENDERED PAGE THAT NAMES NOTHING IS ASKED AGAIN NEXT RUN, not read from its copy.
    (d / "extract.yaml").write_text("platforms:\n  - platform: 試し\n    host: x.jp\n"
                                    "    strategy: rendered\n")
    (d / "works.yaml").write_text(f'candidates:\n  - title: "断られた作品"\n    url: "{urls["断られた作品"]}"\n')
    from remaining import releases as rem
    copy = rem.render_file(urls["断られた作品"], d / "cache")
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text(front)
    real_render = gr.render_page
    gr.render_page = lambda url, cache: pages[url]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            sys.argv = ["releases.py", "--works", str(d / "works.yaml"), "--extract",
                        str(d / "extract.yaml"), "--out", str(d), "--cache", str(d / "cache"),
                        "--retrieved", "2026-12-02"]
            gr.main()
    finally:
        gr.render_page, sys.argv = real_render, real[1]
    s.check(not copy.exists(), "and its cached render is dropped")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "generic.releases"))
