#!/usr/bin/env python3
"""adapters/lint/corpusjson: which modules still open a compiled file by path.

COVERS = ['adapters/lint/corpusjson.py']

WHAT CAN BE WRONG HERE IS WHAT IT MISSES, which is what put it in the tree. §13's readers were
converted one at a time and two CI runs died on the same class, the second on the file the first had
been fixed in. A lint that finds nine of eleven is the same failure one step later.
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import testkit                                                          # noqa: E402
from lint import corpusjson                                             # noqa: E402


def _tree(**files):
    d = pathlib.Path(tempfile.mkdtemp())
    for name, body in files.items():
        p = d / name.replace("__", "/")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return d


def _found(**files):
    d = _tree(**files)
    return {(pathlib.Path(f).name, what.split(",")[0])
            for f, _line, what in corpusjson.findings(sorted(d.rglob("*.py")), root=d)}


def main(s):
    # THE THREE SHAPES THE REAL READERS HAD, each of which was in the tree this morning.
    s.check(("a.py", "names series.json") in _found(
        **{"a.py": 'import json\nx = json.loads(open("data/build/series.json").read())\n'}),
        "a path written whole is found")
    s.check(("b.py", "names series.json") in _found(
        **{"b.py": 'x = (build / "series.json").read_text()\n'}),
        "and one assembled with a slash, where the name sits inside the callee")
    s.check(("c.py", "names works.json") in _found(
        **{"c.py": 'x = json.loads(pathlib.Path(a.build / "works.json").read_text())["works"]\n'}),
        "and one nested two calls deep")

    # ── AND THE COUNTER-CASES, WHICH ARE WHY THIS IS NOT A SUBSTRING SEARCH ───────────────────
    #
    # A GREAT DEAL OF PROSE NAMES THESE FILES. The whole of §13's history is written in comments
    # beside the code that moved, and a lint counting mentions reported 219 findings, most of them
    # sentences. What makes a mention a finding is that it is being READ.
    s.eq(_found(**{"d.py": '"""series.json used to be read here."""\n# and works.json too\n'}), set(),
         "prose naming a corpus file is prose")
    s.eq(_found(**{"e.py": 'ap.add_argument("--series", help="a series.json to read instead")\n'}),
         set(), "and so is an argument's help text")
    # AND A NAME HANDED TO A LOCAL HELPER IS A FINDING, which is the case that got past the first
    # version of this: `adapters/status.py` opened the file through a `read` lambda, so the name
    # and the open sat in different statements and the file read clean until CI died on it.
    s.check(("h.py", "names series.json") in _found(
        **{"h.py": 'read = lambda n: json.loads((b / n).read_text())\nx = read("series.json")\n'}),
        "a name handed to a local helper is found, wherever the open happens")
    s.eq(_found(**{"f.py": '(out / "series.json").write_text(payload)\n'}), set(),
         "writing one is not reading one, which is what `--emit-json` still does")
    # `titles.json` JOINED THE LIST on 2026-08-15, when the last three passes reading it moved to
    # `population`. It is here because the file was the exception for as long as the list existed.
    s.check(("g.py", "names titles.json") in _found(
        **{"g.py": 'x = json.loads(open("data/build/titles.json").read())\n'}),
        "and `titles.json` is on the list now, the last pair §13 had not reached")


    # ── A WORKFLOW STEP IS A READER LIKE ANY OTHER ────────────────────────────────────────────
    #
    # THE ONE THAT BROKE A PRODUCTION RUN. `update.yml` held the field audit as an inline block
    # opening `data/build/feed.json`, §13 stopped writing that file, and the run died on the audit
    # step rather than on anything wrong with the capture. This lint had only ever read Python.
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        wf = root / ".github" / "workflows"
        wf.mkdir(parents=True)
        (wf / "update.yml").write_text(
            "jobs:\n  a:\n    steps:\n"
            "      # this comment names data/build/feed.json and is history, not a step\n"
            "      - run: |\n"
            "          # so is this one, about data/build/series.json\n"
            '          python3 -c \'import json; json.load(open("data/build/feed.json"))\'\n',
            encoding="utf-8")
        got = corpusjson.workflow_findings(root=root)
        s.eq(len(got), 1, "the step that opens the file is the finding")
        s.eq(got[0][0], ".github/workflows/update.yml", "named by the workflow it is in")
        s.eq(got[0][1], 7, "and by the line, because a workflow is long")
        s.check("feed.json" in got[0][2], "saying which file it named")

        (wf / "update.yml").write_text(
            "jobs:\n  a:\n    steps:\n"
            "      # the audit read data/build/feed.json until §13 stopped writing it\n"
            "      - run: python3 adapters/fieldaudit.py\n", encoding="utf-8")
        s.eq(corpusjson.workflow_findings(root=root), [],
             "and a workflow that only remembers the file in a comment is clean")

        # THE LIST OF WHAT AWAITS AN IDENTIFIER IS WRITTEN BY EVERY RUN, and excuses nothing beside it.
        (wf / "update.yml").write_text(
            "      - run: keep data/build/awaiting-identifier.json\n"
            "      - run: keep data/build/awaiting-identifier.json data/build/series.json\n", encoding="utf-8")
        s.eq([(n, "series.json" in what) for _f, n, what in corpusjson.workflow_findings(root=root)],
             [(2, True)], "a step may keep it, and is still refused for another file on the same line")


if __name__ == "__main__":
    sys.exit(testkit.run(main, __file__))
