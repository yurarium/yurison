#!/usr/bin/env python3
"""naming/describe.py: the synopsis a title's own pages state, handed to the naming job.

COVERS = ['adapters/naming/describe.py']
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit                                                          # noqa: E402
import describe as nd                                                   # noqa: E402

# THE HEAD OF ヤンマガWeb's 魔女とJK page as it was served on 2026-12-07, cut to the tags read here,
# with the synopsis shortened. All three descriptions state the same text.
YANMAGA = """<html><head>
<meta name="description" content="魔女とJK。幼馴染であり親友のエミはたまにおかしな行動をとる‥‥。JK二人が繰り広げる新感覚友情譚！">
<meta property="og:title" content="『魔女とJK』 【無料公開中】 | ヤンマガWeb">
<meta property="og:description" content="魔女とJK。幼馴染であり親友のエミはたまにおかしな行動をとる‥‥。JK二人が繰り広げる新感覚友情譚！">
<meta name="twitter:description" content="魔女とJK。幼馴染であり親友のエミはたまにおかしな行動をとる‥‥。JK二人が繰り広げる新感覚友情譚！">
</head><body></body></html>"""
TEXT = "魔女とJK。幼馴染であり親友のエミはたまにおかしな行動をとる‥‥。JK二人が繰り広げる新感覚友情譚！"


def main(s):
    s.eq(nd.descriptions(YANMAGA), [TEXT],
         "a page stating one synopsis in three tags gives it once")
    s.eq(nd.descriptions("<meta content='二人の話 &amp; その後' property='og:description'>"
                         "<meta name=\"description\" content=\"別の 説明\n  です\">"),
         ["二人の話 & その後", "別の 説明 です"],
         "attributes in either order and either quote are read, unescaped, with whitespace folded, "
         "og:description first")
    s.eq(nd.descriptions('<meta property="og:title" content="題名"><meta name="keywords" content="百合">'),
         [], "a title or keywords tag is not a synopsis")
    s.eq(nd.descriptions(None), [], "a page that did not load states nothing")
    s.eq(len(nd.descriptions(f'<meta name="description" content="{"あ" * 900}">')[0]), nd.LONGEST,
         "a long synopsis is cut")

    rules = {"yanmaga.jp": ["/api/"], "closed.example": ["/"], "part.example": ["/comics/*"]}
    s.check(nd.permitted("https://yanmaga.jp/comics/%E9%AD%94", rules),
            "a page outside every disallowed path may be read")
    s.check(not nd.permitted("https://yanmaga.jp/api/x?y=1", rules), "a disallowed path may not")
    s.check(not nd.permitted("https://closed.example/anything", rules),
            "Disallow: / refuses the whole host")
    s.check(not nd.permitted("https://part.example/comics/1", rules),
            "a trailing * matches as a prefix")
    s.check(nd.permitted("https://open.example/a", rules), "a host with no rules is open")
    s.check(not nd.permitted("https://x.jp/作品/1", {"x.jp": ["/%E4%BD%9C%E5%93%81"]}),
            "a rule written encoded refuses the address as the data holds it")
    s.check(not nd.permitted("https://x.jp/%E4%BD%9C%E5%93%81/1", {"x.jp": ["/作品"]}),
            "and a rule written raw refuses the address as it is sent")

    pages = {"https://yanmaga.jp/comics/a": YANMAGA,
             "https://yanmaga.jp/comics/b": YANMAGA,
             "https://closed.example/c": '<meta name="description" content="読んではいけない">'}
    asked = []

    def read(url):
        asked.append(url)
        return pages.get(url)

    items = [{"key": "魔女とJK", "pages": ["https://yanmaga.jp/comics/a", "https://yanmaga.jp/comics/b",
                                          "https://closed.example/c", "https://refused.example/d"]},
             {"key": "読めない", "pages": ["https://refused.example/e"]},
             {"key": "名前あり", "named_as": "Named", "pages": ["https://yanmaga.jp/comics/a"]}]
    out = nd.describe(items, read, rules)
    s.eq(out[0].get("synopsis"), [{"url": "https://yanmaga.jp/comics/a", "text": TEXT}],
         "a title gets the synopsis its pages state, once, with the page it came from")
    s.check("https://closed.example/c" not in asked, "a page robots.txt refuses is never fetched")
    s.check("synopsis" not in out[1], "a title whose pages say nothing gets no synopsis field")
    s.check("synopsis" not in out[2] and "https://yanmaga.jp/comics/a" == asked[0]
            and asked.count("https://yanmaga.jp/comics/a") == 1,
            "a title asked only for its words is not read for a synopsis")

    # A TEXT TWO TITLES SHARE ON ONE HOST is the site's own blurb and goes from both.
    blurb = '<meta name="description" content="無料で読める漫画サイト">'
    site = {"https://p.example/1": blurb, "https://p.example/2": blurb,
            "https://q.example/3": blurb, "https://p.example/4": YANMAGA}
    two = nd.describe([{"key": "一", "pages": ["https://p.example/1", "https://p.example/4"]},
                       {"key": "二", "pages": ["https://p.example/2"]},
                       {"key": "三", "pages": ["https://q.example/3"]}], site.get, {})
    s.eq([it.get("synopsis") for it in two],
         [[{"url": "https://p.example/4", "text": TEXT}], None,
          [{"url": "https://q.example/3", "text": "無料で読める漫画サイト"}]],
         "a text two titles share on one host is dropped from both, and the field goes where "
         "nothing is left; the same text alone on another host is kept")

    # THE TIME ALLOWED: what was read before it ran out is kept, and nothing after is asked.
    ticks = []
    late = nd.describe([{"key": "早", "pages": ["https://yanmaga.jp/comics/a"]},
                        {"key": "遅", "pages": ["https://yanmaga.jp/comics/b"]}],
                       lambda u: (ticks.append(u), YANMAGA)[1], {}, done=lambda: len(ticks) >= 1)
    s.eq((ticks, "synopsis" in late[0], "synopsis" in late[1]),
         (["https://yanmaga.jp/comics/a"], True, False),
         "once the time runs out no page is read, and what was read is kept")

    R = nd.net.Result
    got = []
    answers = {"https://ok.example/a": R(YANMAGA, 200, "https://ok.example/a", None, False, None,
                                         "ok.example", 1, None),
               "https://ok.example/gone": R(YANMAGA, 200, "https://ok.example/", "https://ok.example/",
                                            False, None, "ok.example", 1, None),
               "https://slow.example/a": R(None, None, "https://slow.example/a", None, False,
                                           "timed out", "slow.example", 1, None)}

    def fetch(url):
        got.append(url)
        return answers.get(url)

    clock = [0.0]
    read, done = nd.reader(fetch, lambda: clock[0], 10.0)
    s.eq(nd.descriptions(read("https://ok.example/a")), [TEXT], "a page that answered is read")
    s.eq(read("https://ok.example/gone"), None,
         "a page redirected to the top page states nothing, since it is not the page asked for")
    answers["https://ok.example/comics/w/ep1"] = R(YANMAGA, 200, "x", "https://ok.example/viewer/comics/w/ep1?cid=1",
                                                   False, None, "ok.example", 1, None)
    s.eq(nd.descriptions(read("https://ok.example/comics/w/ep1")), [TEXT],
         "a redirect that keeps the host and the page's own segment, an episode sent to its viewer, "
         "is the same page and is read")
    s.check(not nd.same_page("https://ok.example/comics/w/ep1", "https://other.example/viewer/comics/w/ep1"),
            "a redirect to another host is not the same page")
    s.check(not nd.same_page("https://ok.example/comics/w/ep1", "https://ok.example/comics/w"),
            "nor is one up to a listing that drops the page's segment")
    s.check(not nd.same_page("https://yawaspi.com/oyasumi/index.html", "https://yawaspi.com/index.html"),
            "nor is a generic last segment kept on the site's own top page")
    s.check(not nd.same_page("https://ok.example/detail?id=1", "https://ok.example/detail"),
            "nor is a page named by its query sent where the query is gone")
    s.check(nd.same_page("https://ok.example/detail?id=1", "https://ok.example/app/detail?id=1"),
            "a page that keeps its path and its query is the same page")
    s.eq(nd.encoded("https://ichijinsha.example/作品/1?q=a b"),
         "https://ichijinsha.example/%E4%BD%9C%E5%93%81/1?q=a%20b",
         "an address outside ASCII is percent-encoded before it is sent")
    s.eq(nd.encoded("https://yanmaga.jp/comics/%E9%AD%94"), "https://yanmaga.jp/comics/%E9%AD%94",
         "and one already encoded is left as it is")
    answers["https://ok.example/%E4%BD%9C/1"] = R(YANMAGA, 200, "x", "https://ok.example/viewer/%E4%BD%9C/1",
                                                  False, None, "ok.example", 1, None)
    s.eq(nd.descriptions(read("https://ok.example/作/1")), [TEXT],
         "an address outside ASCII is compared with its redirect as it was sent, encoded")
    answers["https://page.example/403"] = R(None, 403, "https://page.example/403", None, False, None,
                                            "page.example", 1, None)
    answers["https://page.example/ok"] = answers["https://ok.example/a"]
    s.eq((read("https://page.example/403"), nd.descriptions(read("https://page.example/ok"))),
         (None, [TEXT]), "a page the host refuses by status does not close the host's other pages")
    answers["https://busy.example/1"] = R(None, 429, "https://busy.example/1", None, False, None,
                                          "busy.example", 1, None)
    s.eq((read("https://busy.example/1"), read("https://busy.example/2"), "https://busy.example/2" in got),
         (None, None, False), "a host that asks us to wait is not asked again in the run")
    s.eq((read("https://slow.example/a"), read("https://slow.example/b")), (None, None),
         "a host that fails states nothing")
    s.eq(got.count("https://slow.example/b"), 0, "and is not asked again in the same run")
    s.check(not done(), "the time allowed has not run out before the deadline")
    clock[0] = 10.0
    s.check(done(), "and has once the clock reaches it")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "naming.describe"))
