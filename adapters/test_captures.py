#!/usr/bin/env python3
"""captures.py: parse a big capture once, and notice when it changes."""
import json
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import captures  # noqa: E402
import testkit  # noqa: E402

COVERS = ["adapters/captures.py"]


def main(s):
    unreached_works_are_carried(s)
    one_shape_and_a_copy(s)
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        cap, root = d / "cap.yaml", d / "cache"
        cap.write_text("works:\n  - title: A\n")

        captures._MEMO.clear()
        s.eq(captures.load(cap, root)["works"][0]["title"], "A", "a capture is parsed and returned")
        s.eq(len(list(root.glob("*.json"))), 1, "and a sidecar is written beside it")

        # THE SIDECAR IS WHAT IS READ NEXT TIME, which is the point. Proved by making it disagree
        # with the source: if the YAML were re-read, the answer would be A.
        side = next(root.glob("*.json"))
        side.write_text(json.dumps({"works": [{"title": "FROM CACHE"}]}))
        captures._MEMO.clear()
        s.eq(captures.load(cap, root)["works"][0]["title"], "FROM CACHE",
             "a second ask is answered from the sidecar rather than from YAML")

        # A CAPTURE THAT WAS REWRITTEN MUST NOT BE ANSWERED FROM THE OLD PARSE. The key carries the
        # size and the modification time, so a rewrite misses.
        time.sleep(0.01)
        cap.write_text("works:\n  - title: B\n  - title: C\n")
        captures._MEMO.clear()
        s.eq(len(captures.load(cap, root)["works"]), 2, "a rewritten capture is parsed again")

        # Same size, different content, different mtime: the mtime is why this is caught.
        time.sleep(0.01)
        cap.write_text("works:\n  - title: X\n  - title: Y\n")
        captures._MEMO.clear()
        s.eq(captures.load(cap, root)["works"][0]["title"], "X",
             "and so is one rewritten to the same length")

        # WITHIN ONE PROCESS the memo answers, which is the repeat this was written for: four
        # budgets and status.py asked for the same file in one deploy.
        captures._MEMO.clear()
        first = captures.load(cap, root)
        import yaml as _yaml
        parse = _yaml.safe_load
        try:
            _yaml.safe_load = lambda *a, **k: (_ for _ in ()).throw(AssertionError("parsed again"))
            again = captures.load(cap, root)
        finally:
            _yaml.safe_load = parse
        s.check(again == first and again is not first,
                "one parse per file per process, and each caller gets its own copy")

        # A truncated sidecar is a miss, not an error. The source is still on disk.
        side = next(root.glob("*.json"))
        side.write_text("{ this is not json")
        captures._MEMO.clear()
        s.eq(captures.load(cap, root)["works"][0]["title"], "X",
             "a corrupt sidecar falls back to the capture rather than raising")

        s.eq(captures.load(d / "absent.yaml", root), {},
             "a capture that is not there is empty, which is what every caller does with one")

        # An unwritable cache costs speed and nothing else.
        captures._MEMO.clear()
        s.eq(captures.load(cap, d / "nowhere" / "deep" / "cache")["works"][0]["title"], "X",
             "and a cache directory that cannot be written still returns the right answer")


def one_shape_and_a_copy(s):
    """A date is the same type from YAML and from the sidecar, and a caller's edit stays its own."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "c.yaml"
        f.write_text("retrieved: 2026-11-30\nworks: []\n")
        side = pathlib.Path(d) / "side"
        captures._MEMO.clear()
        cold = captures.load(f, root=side)
        captures._MEMO.clear()
        warm = captures.load(f, root=side)
        s.eq((type(cold["retrieved"]), type(warm["retrieved"])), (str, str),
             "a cold and a warm cache give the same type")
        cold["works"].append("edited")
        s.eq(captures.load(f, root=side)["works"], [], "and editing one result changes no other")


def unreached_works_are_carried(s):
    """A work this run did not answer keeps its last rows, marked with the day they were read."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "p.yaml"
        f.write_text("retrieved: 2026-11-30\nworks:\n"
                     "  - work_title: A\n    url: https://x/a\n    chapters: [{title: 1}]\n"
                     "  - work_title: B\n    url: https://x/b\n    chapters: [{title: 2}]\n"
                     "  - work_title: C\n    url: https://x/c\n    read: '2026-10-01'\n")
        # B LEFT THE TARGET LIST. Whether it is let go is the registry's answer, not the list's.
        # The capture under test sits INSIDE the tree that is searched for holders, as it does in
        # the checkout, so its own copy of B is in view and must not count.
        root = pathlib.Path(d) / "source"
        (root / "webpages").mkdir(parents=True)
        f = root / "webpages" / "p.yaml"
        f.write_text(pathlib.Path(d, "p.yaml").read_text())
        reg = pathlib.Path(d) / "works.yaml"
        one = ("works:\n  - id: w00001\n    anchors: ['web:https://x/b', 'web:https://y/b2']\n"
               "  - id: w00002\n    anchors: ['web:https://z/other']\n")
        reg.write_text(one)

        def run():
            captures._MEMO.clear()
            return [w["url"] for w in captures.carried_works(
                f, done={"https://x/a"}, wanted={"https://x/a", "https://x/c"},
                root=root, registry=reg)]
        s.eq(run(), ["https://x/b", "https://x/c"],
             "an answered work is replaced, and an untargeted one no other capture holds is kept, "
             "the file's own copy not counting (PERSISTENCE-PLAN step 3)")
        got = captures.carried_works(f, done={"https://x/a"}, wanted={"https://x/a"},
                                     root=root, registry=reg)
        s.eq(got[1]["read"], "2026-10-01", "a carried work keeps the day it was really read")
        (root / "comparators").mkdir()
        (root / "comparators" / "list.yaml").write_text(
            "works:\n  - url: https://y/b2\n    chapters: [{title: 1}]\n")
        s.eq(run(), ["https://x/b", "https://x/c"], "a comparator naming the work does not hold it")
        (root / "webpages" / "bylines.yaml").write_text(
            "works:\n  - url: https://y/b2\n    author: 誰か\n")
        s.eq(run(), ["https://x/b", "https://x/c"],
             "nor does a file that names it and records none of its chapters")
        (root / "webpages" / "backfill.yaml").write_text(
            "works:\n  - url: https://y/b2\n    chapters: [{title: 1}]\n")
        s.eq(run(), ["https://x/b", "https://x/c"], "nor a file rebuilt each run")
        (root / "gigaviewer").mkdir()
        (root / "gigaviewer" / "z.yaml").write_text(
            "works:\n  - url: https://z/other\n    chapters: [{title: 1}]\n")
        s.eq(run(), ["https://x/b", "https://x/c"], "nor another work's capture")
        (root / "gigaviewer" / "y.yaml").write_text(
            "works:\n  - url: https://y/b2\n    chapters: [{title: 1}]\n")
        s.eq(run(), ["https://x/c"],
             "and a capture holding the same work's chapters, at another address, lets it go")
        (root / "gigaviewer" / "y.yaml").write_text("works: []\n")
        s.eq(run(), ["https://x/b", "https://x/c"],
             "and a holder rewritten in the same process without it is seen at once, a holder "
             "sorting after this file not counting")
        # TWO FILES HOLDING ONE WORK, read before either is written, as Stage A runs them: exactly
        # one of them lets it go.
        mine = root / "webpages" / "p.yaml"
        later = root / "zz" / "q.yaml"
        later.parent.mkdir()
        later.write_text("works:\n  - url: https://y/b2\n    chapters: [{title: 1}]\n")
        held = captures.holders(root, reg)
        s.eq([captures.held_elsewhere(mine, "https://x/b", root, reg, _held=held),
              captures.held_elsewhere(later, "https://y/b2", root, reg, _held=held)],
             [False, True],
             "of two files holding one work, the earlier in a fixed order keeps it and the "
             "later lets it go, whichever runs first")
        later.unlink()
        (root / "gigaviewer" / "y.yaml").write_text("works: [{url: https://y/b2, chapters: [")
        s.eq(run(), ["https://x/b", "https://x/c"],
             "a file caught halfway through another adapter's write holds nothing")
        f = pathlib.Path(d) / "p.yaml"
        captures._MEMO.clear()
        got = captures.carried_works(f, done=set())
        s.eq([(w["url"], w["read"]) for w in got][:2],
             [("https://x/a", "2026-11-30"), ("https://x/b", "2026-11-30")],
             "and a work with no `read` takes the file's last `retrieved`")
        s.eq(got[0]["episodes"], [{"title": 1}], "with its chapters under the writer's own name")


if __name__ == "__main__":
    raise SystemExit(testkit.run(main, pathlib.Path(__file__).name))
