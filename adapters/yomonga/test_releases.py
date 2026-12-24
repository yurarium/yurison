#!/usr/bin/env python3
"""yomonga/releases.py: free windows, including the ones that have already closed.

COVERS = ['adapters/yomonga/releases.py']
"""
import datetime as dt
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit
import releases as ym


def ep(name, y, m, d, ends=None):
    end = f'<span class="publish-end-date">{ends}</span>' if ends else ""
    return (f'<div class="episode-list"><span class="update-date">{y}/{m}/{d}</span>'
            f'<span class="episode-name">{name}</span>{end}</div>')


def main(s):
    today = dt.date(2026, 8, 3)

    s.eq(ym.episodes("", today), [], "an empty page yields no episodes")

    rows = {r["title"]: r for r in ym.episodes(
        ep("第1話", 2026, 7, 1) +
        ep("第2話", 2026, 7, 8, "2026/09/01") +
        ep("第3話", 2026, 6, 1, "2026/07/01"), today)}
    s.eq(len(rows), 3, "all three episodes are read")
    s.eq(rows["第1話"]["updated"], "2026-07-01", "single-digit months and days are padded")

    # No stated end means listed as readable, so free.
    s.eq(rows["第1話"]["access_modes"], ["free"], "no stated end means free")
    s.eq(rows["第2話"]["access_modes"], ["free"], "a window still open is free")
    s.eq(rows["第2話"]["free_until"], "2026-09-01", "and the end is carried for the reader")

    # THE ONE THAT MATTERS. A window that closed last month is not free now, and reporting it as
    # free sends a reader to a paywall, which is the single thing this field exists to prevent.
    s.eq(rows["第3話"]["access_modes"], ["purchase"], "a window that has passed is no longer free")
    s.eq(rows["第3話"]["free_until"], "2026-07-01", "the past end is still recorded as a fact")

    # An episode missing either half is skipped rather than half-recorded.
    s.eq(ym.episodes('<div class="episode-list"><span class="episode-name">x</span></div>', today),
         [], "an episode with no date is skipped")

    # THE CHAPTERS THE PAGE SAYS HAVE ENDED. The notice sits in an episode-list block of its own
    # whose class is not the bare `episode-list`, so it is never read as an episode.
    notice = ('<div class="episode-list episode-list-button">\n        <span>Chapter.7　第４話-１〜'
              'Chapter.24　第12話-２の公開は終了しました。</span>\n        <a>単行本で読む</a>\n    </div>')
    s.eq(ym.withdrawn(notice), ("Chapter.7　第４話-１〜Chapter.24　第12話-２", "Chapter.24　第12話-２"),
         "a range of ended chapters is kept in its words, and its last chapter is the furthest run")
    s.eq(ym.withdrawn("<span>第3話の公開は終了しました。</span>"), ("第3話", "第3話"),
         "and a single ended chapter is its own last")
    s.eq(ym.withdrawn("<p>nothing</p>"), (None, None), "a page with no notice says nothing")
    # REWORDED, IT IS SAID TO BE UNREAD, wherever it stands in the page, and nothing else is.
    listed = (ep("第1話", 2026, 7, 1, "2026/08/18に公開終了")
              + '<div class="publish-end-date disable">に公開終了</div>')      # 宝石を飼う, whose window is unstated
    other = notice.replace("の公開は終了しました", "は配信を終了いたしました")
    s.eq([bool(ym.unread_notice(x)) for x in (notice + listed, listed, listed + other, other + listed, "", None)],
         [False, False, True, True, False, False], "a notice in other words is reported")
    s.eq([bool(ym.unread_notice(f"<p>{x}</p>")) for x in (
        "公開終了まであと3日", "無料公開は8月末で終了します", "配信停止作品について", "掲載は終了となりました",
        "第1話〜第3話の配信は終わりました", "公開を停止しております", "公開を終了した話")], [False] * 3 + [True] * 4,
         "one that has ended is reported, and not one that will or a link about it")
    s.check("第12話-２は配信を終了" in ym.unread_notice(other + listed), "in the page's words")
    kept = {"withdrawn": "Chapter.7〜Chapter.24", "withdrawn_through": "Chapter.24"}
    s.eq([ym.with_last_notice(dict(now), last).get("withdrawn_through") for now, last in (
        ({"withdrawn": None}, kept), ({"withdrawn": "第9話", "withdrawn_through": "第9話"}, kept),
        ({"withdrawn": None}, None), ({"withdrawn": None}, {"url": "x"}))],
         ["Chapter.24", "第9話", None, None], "the last notice read stands until the page gives another")
    first = ym.with_last_notice({"withdrawn": None}, kept, "2026-12-24")
    again = ym.with_last_notice({"withdrawn": None}, first, "2026-12-25")
    s.eq(ym.with_last_notice({"withdrawn": None}, dict(kept, read="2026-12-20"), "2026-12-24")["withdrawn_read"],
         "2026-12-20", "a work whose page was not reached that day was last read before it")
    s.check([first["withdrawn_read"], again["withdrawn_read"]] == ["2026-12-24"] * 2
            and any("withdrawn_read" in x for x in ym.work_lines(dict(again, work_title="x", url="u", episodes=[])))
            and "withdrawn_read" not in ym.with_last_notice(dict(kept), kept, "2026-12-24"),
            "and says the day it was last on the page")
    # AND THE PASS DOES BOTH, over two reads of one work.
    import contextlib, io, tempfile, yaml
    real = ym.get, ym.MIN_WORKS, sys.argv
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "w.yaml").write_text(json.dumps({"works": [{"work_title": "x", "url": "https://y.jp/1"}]}))
        said = io.StringIO()
        try:
            ym.MIN_WORKS = 1
            for day, page in (("2026-08-03", notice + listed), ("2026-08-04", other + listed)):
                ym.get = lambda url, page=page: page
                sys.argv = ["x", "--works", str(d / "w.yaml"), "--out", str(d), "--retrieved", day]
                with contextlib.redirect_stdout(said):
                    ym.main()
        finally:
            ym.get, ym.MIN_WORKS, sys.argv = real
        w = yaml.safe_load((d / f"{ym.PLATFORM}.yaml").read_text())["works"][0]
        s.eq((w["withdrawn_through"], str(w["withdrawn_read"]), said.getvalue().count("notice not read")),
             ("Chapter.24　第12話-２", "2026-08-03", 1), "the pass keeps the notice and warns of the new wording")
    s.eq(ym.episodes(notice + ep("第1話", 2026, 7, 1), today)[0]["title"], "第1話",
         "and the notice is not an episode")

    # AND THE CAPTURE CARRIES IT, with each chapter's closing day, which together say what was put
    # back. Read back as the build reads it.
    import yaml
    w = {"work_title": "鬼売れ", "url": "https://www.yomonga.com/titles/2514/",
         "withdrawn": "Chapter.7〜Chapter.24", "withdrawn_through": "Chapter.24",
         "episodes": [{"title": "Chapter.4", "updated": "2026-12-21", "access_modes": ["free"],
                       "free_until": "2027-01-18"}]}
    got = yaml.safe_load("works:\n" + "\n".join(ym.work_lines(w)))["works"][0]
    s.eq([got.get("withdrawn_through"), str(got["chapters"][0].get("free_until"))],
         ["Chapter.24", "2027-01-18"], "the capture keeps the last ended chapter and each window")

    # The author block sits among promotional furniture, and a banner is not a person.
    s.eq(ym.author('<p>漫画：山田太郎</p>'), "山田太郎", "an author is read from the credit")
    s.check(ym.author('<p>漫画：バナー</p>') is None, "a banner is refused as an author")
    s.check(ym.author("<html>nothing</html>") is None, "a page with no author yields None")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "yomonga.releases"))
