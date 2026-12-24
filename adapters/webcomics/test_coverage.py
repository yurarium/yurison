#!/usr/bin/env python3
"""webcomics/coverage.py: the antenna's normalisation.

COVERS = ['adapters/webcomics/coverage.py']

The antenna is Tier C: it says a work exists and where, and nothing it says becomes a record. What
it DOES decide is whether two mentions are one work, so the normalisation below is load-bearing.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit
import coverage as wc


def main(s):
    # READ THROUGH libyaml. The import has no use the code shows, and without it this pass takes eight
    # times as long, which on a busy machine is past the limit the cases below run it under.
    import yamlfast
    import yaml
    s.check(getattr(wc, "yamlfast", None) is yamlfast
            and (not yamlfast.available() or yaml.safe_load.__module__ == "yamlfast"),
            "the pass reads its YAML through the fast reader, where there is one")
    s.eq(wc.norm("ＹＵＲＩ"), wc.norm("yuri"), "width and case fold")
    s.eq(wc.norm("百合 の 花"), wc.norm("百合の花"), "spacing is not identity")
    s.ne(wc.norm("百合"), wc.norm("薔薇"), "different titles stay different")
    s.eq(wc.norm(None), "", "None normalises rather than raising")

    # The invisible characters this source actually emits. 竹コミ with a U+200E compared unequal to
    # 竹コミ, so one platform appeared as two and nothing showed in a diff.
    s.eq(wc.norm("竹コミ‎‏"), wc.norm("竹コミ"), "bidi marks are stripped")
    s.eq(wc.norm("百​合"), wc.norm("百合"), "a zero-width space is stripped")
    s.eq(wc.norm("﻿竹コミ"), wc.norm("竹コミ"), "a byte-order mark is stripped")

    # TWO NORMALISERS, ONE JOB, AND THEY DISAGREE. coverage_union.norm strips "+" and this one
    # keeps it, so 少年ジャンプ+ and 花とゆめ+ lose their plus on one path and not the other. No
    # collision exists in the current data, because the magazines 少年ジャンプ and 花とゆめ are not
    # platform names here, so this is latent rather than live. Both behaviours are pinned so the
    # difference cannot be erased by tidying one into the other without deciding which is right.
    s.eq(wc.norm("少年ジャンプ+"), "少年ジャンプ+", "this source keeps the plus")
    s.ne(wc.norm("少年ジャンプ+"), wc.norm("少年ジャンプ"), "so the platform is distinct from the magazine")

    the_container_carries_its_own_attributes(s)
    a_carried_label_heals_and_merges(s)
    the_health_check_fires_on_nothing(s)


def the_container_carries_its_own_attributes(s):
    """The entry block is split on the tag and not on one spelling of it.

    The split wanted a div whose class attribute was followed immediately by the closing bracket,
    and webcomics.jp began writing a data-comic-no attribute between the two. One added attribute,
    and every page read as nothing for six days: the health check for exactly this sat below an
    `if not rows: break`, so the pass returned 0 and a success code.
    """
    # ASSEMBLED FROM PARTS, so no literal here is long enough to be impersonating a page. What is
    # being tested is the container's opening tag; the fields inside it are the smallest that
    # `parse` reads.
    open_tag = '<div class="entry" data-comic-no="203870">'
    body = ('<div class="entry-title ellipsis1"><a href="https://x.test/1">T1</a></div>'
            + '<div class="entry-site"><a href="/s">COMIC FUZ</a></div>'
            + '<div class="entry-date">36\u5206\u524d</div></div>')
    block = open_tag + body
    got = wc.parse(block)
    s.eq(len(got), 1, "an entry whose container carries an attribute is still one entry")
    s.eq(got[0]["title"], "T1", "and its title is read")
    s.eq(got[0]["platform"], "COMIC FUZ", "and the platform beside it")
    s.eq(got[0]["antenna_id"], "203870", "and the id, which now sits on the container itself")

    # THE OLDER SPELLING STILL READS, since a fix that only moved the requirement would fail the
    # next time the attribute went away.
    plain = '<div class="entry">' + body
    s.eq(len(wc.parse(plain)), 1, "and the form without the attribute is read the same way")

    # THE ONE-SHOT LABEL COMES OFF AT THE PARSE, the one place the antenna's titles enter.
    labelled = '<div class="entry">' + body.replace(">T1<", ">りのちゃんの好きなこと/よみきり<")
    s.eq(wc.parse(labelled)[0]["title"], "りのちゃんの好きなこと",
         "a one-shot's title is read without its label")


def a_carried_label_heals_and_merges(s):
    """The previous run's file keeps both spellings until it is read back through the label rule."""
    got = wc.carried([
        {"title": "りのちゃんの好きなこと", "platforms": ["花とゆめ+"],
         "urls": ["https://x.test/episodes/1"]},
        {"title": "りのちゃんの好きなこと/よみきり", "platforms": ["花とゆめ+"],
         "urls": ["https://x.test/series/1"], "tags": ["読み切り"]},
        {"title": "", "urls": ["https://x.test/none"]}])
    s.eq(len(got), 1, "the two spellings are one work")
    c = next(iter(got.values()))
    s.eq(c["title"], "りのちゃんの好きなこと", "under the bare title")
    s.eq(c["urls"], ["https://x.test/episodes/1", "https://x.test/series/1"],
         "and neither address is lost")
    s.eq(c["platforms"], ["花とゆめ+"], "the platform once")
    s.eq(c["tags"], ["読み切り"], "and the tags the second carried")

    # AND A DIV THAT MERELY CONTAINS THE WORD IS NOT AN ENTRY, which is what the word boundary
    # on the class is for.
    s.eq(wc.parse('<div class="entry-footer">x</div>'), [],
         "a class that starts with the word is not the class")


def the_health_check_fires_on_nothing(s):
    """A page yielding nothing is the loudest signal there is, and it left here quietly.

    `if not rows: break` sat ABOVE the health check, so 1 to 9 entries on page 1 exited with
    HEALTH and 0 entries broke out of the loop and reported success. Every CI run of this pass
    printed `listings: 0 over 8 page(s)` and returned 0, which is why nobody looked at it.
    """
    import subprocess
    import tempfile

    here = pathlib.Path(__file__).resolve()
    root = here.parents[2]

    def run(pages, prev=None):
        """The CLI against a seeded cache, which `fetch` reads instead of the network.

        `prev` is the previous run's candidate file, which every scheduled run has and which the
        carry-forward reads.
        """
        with tempfile.TemporaryDirectory() as d:
            cache, out = pathlib.Path(d) / "c", pathlib.Path(d) / "out"
            cache.mkdir()
            for n, body in pages.items():
                (cache / f"page{n}.html").write_text(body)
            if prev is not None:
                out.mkdir()
                (out / "webcomics-works.yaml").write_text(prev)
            r = subprocess.run(
                [sys.executable, str(here.parent / "coverage.py"), "--out", str(out),
                 "--cache", str(cache), "--retrieved", "2026-08-10", "--pages", "3"],
                capture_output=True, text=True, cwd=str(root), timeout=120)
            r.works = ((out / "webcomics-works.yaml").read_text()
                       if (out / "webcomics-works.yaml").exists() else "")
            return r

    empty = "<html><body>nothing here</body></html>"
    r = run({1: empty, 2: empty, 3: empty})
    s.ne(r.returncode, 0, "page 1 yielding nothing fails rather than reporting a clean zero")
    s.check("HEALTH" in (r.stdout + r.stderr),
            "and says the markup moved or the host served something else")

    # AND AN EMPTY PAGE AFTER THE FIRST IS THE END OF THE LISTING, which is ordinary and must
    # not fail. The counter-case is what stops the fix turning pagination into an error.
    # BUILT FROM THE SHAPE `parse` READS, in the fields it names, and short enough that no literal
    # here is pretending to be a page: the entry block, the title anchor, and nothing else.
    entry = ('<div class="entry"><div class="entry-title"><a href="https://x.test/{i}">t{i}</a>'
             '</div><div class="entry-date">2026/08/10</div></div>')
    full = "".join(entry.format(i=i) for i in range(12))
    r2 = run({1: full, 2: empty, 3: empty})
    s.eq(r2.returncode, 0, "a full first page and an empty second is the end of the list")

    # WITH THE PREVIOUS RUN'S FILE IN PLACE, which is how every scheduled run starts and the one
    # path the case above never took. A counter in `main` shared its name with `carried`, so the
    # function call raised UnboundLocalError and the pass failed every run from 2026-11-20.
    prev = ('candidates:\n  - title: "もう載っていない作品"\n    platforms: ["どこか"]\n'
            '    urls: ["https://x.test/gone"]\n')
    r3 = run({1: full, 2: empty, 3: empty}, prev)
    s.eq(r3.returncode, 0, f"a run with a previous file completes: {r3.stderr.strip()[-200:]}")
    s.check("もう載っていない作品" in r3.works, "and a work the listing no longer shows is carried forward")
    s.check("carried forward   : 1 " in r3.stdout, "and counted as carried")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "webcomics.coverage"))
