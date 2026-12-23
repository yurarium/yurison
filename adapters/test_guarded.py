#!/usr/bin/env python3
"""guarded.py: a step that fails is undone, recorded, and does not stop the run.

COVERS = ['adapters/guarded.py']
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import guarded
import testkit

SCRIPT = str(pathlib.Path(guarded.__file__).resolve())


def main(s):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "names").mkdir()
        (d / "names" / "a").write_text("good")
        (d / "db").write_text("good")
        spoil = ("import pathlib,sys; pathlib.Path('names/a').write_text('half'); "
                 "pathlib.Path('names/new').write_text('x'); pathlib.Path('db').unlink(); "
                 "pathlib.Path('made').write_text('x'); print('it broke'); sys.exit(1)")
        rep = d / "r.json"

        def run(*extra, code=spoil, env=None):
            rep.unlink(missing_ok=True)
            r = subprocess.run([sys.executable, SCRIPT, "run", "--id", "mint", "--report", str(rep),
                                *extra, "--", sys.executable, "-c", code], cwd=d,
                               capture_output=True, text=True, env=dict(os.environ, **(env or {})))
            return r, json.loads(rep.read_text())[0]

        r, o = run("--restore", "names", "db", "made")
        s.eq(r.returncode, 0, "a failing step does not stop the run")
        s.eq((o["id"], o["ok"], o["error"]), ("mint", False, "it broke"),
             "its failure is in the report with the reason")
        s.eq(sorted(p.name for p in (d / "names").iterdir()), ["a"], "a file it added is gone")
        s.eq([(d / "names" / "a").read_text(), (d / "db").read_text(), (d / "made").exists()],
             ["good", "good", False],
             "what it changed, what it deleted and what was not there before are as they stood")

        r, o = run("--restore", "names", code="import pathlib; pathlib.Path('names/a').write_text('new')")
        s.eq((o["ok"], (d / "names" / "a").read_text()), (True, "new"), "a step that works keeps its work")

        # BACK TO AN EARLIER STATE, for a compile broken by what an earlier step added.
        subprocess.run([sys.executable, SCRIPT, "keep", str(d / "kept"), "names"], cwd=d, check=True)
        (d / "names" / "a").write_text("minted since")
        run("--restore", "names", "db", "--back-to", str(d / "kept"),
            code="import sys; sys.exit(1)")
        s.eq((d / "names" / "a").read_text(), "new", "it can go back past the steps before it")
        s.eq((d / "db").read_text(), "good", "and a path that was never kept is left alone")

        _r, o = run("--minutes", "0.02", code="import time; time.sleep(30)")
        s.check(not o["ok"] and "did not finish" in o["error"], "a step that hangs is a failed step")

        r = subprocess.run([sys.executable, SCRIPT, "run", "--id", "x", "--report", str(rep), "--",
                            str(d / "no-such-command")], cwd=d, capture_output=True, text=True)
        s.eq((r.returncode, json.loads(rep.read_text())[-1]["ok"]), (0, False),
             "a command that cannot be started is a failed step too")
        rep.write_text('[{"id": "a", "ok": tr')
        r = subprocess.run([sys.executable, SCRIPT, "run", "--id", "x", "--report", str(rep), "--",
                            sys.executable, "-c", ""], cwd=d, capture_output=True, text=True)
        s.eq((r.returncode, [(o["id"], o["ok"]) for o in json.loads(rep.read_text())]),
             (0, [("report:torn", False), ("x", True)]), "and a report cut short does not stop the run")

        summary = d / "summary.md"
        run("--summary", "Credits", "--hide", "SKIP", code="print('one'); print('SKIP two')",
            env={"GITHUB_STEP_SUMMARY": str(summary)})
        s.eq(summary.read_text(), "### Credits\n\n```\none\n```\n",
             "the output is added to the run's summary without the lines to hide")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "guarded"))
