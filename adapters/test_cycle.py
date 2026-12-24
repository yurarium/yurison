#!/usr/bin/env python3
"""cycle: the two halves run together, and the proof is carried by one of them.

COVERS = ['cycle.py', '.githooks/pre-push', 'adapters/relational/__init__.py']

THE ONE THAT MATTERS is `--proved-by`. It tells the gate that another process is proving the checks
can fail, which is only sound while this driver reports failure when that process fails. A driver
that passed with a failing test half would have turned the flag into a way of skipping the proof.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cycle
import testkit


def main(s):
    fast, full = cycle.plan(False), cycle.plan(True)
    s.check("--proved-by" in fast["gate"], "the fast path tells the gate who is proving it")
    s.check("--proved-by" not in full["gate"], "--full has each half prove itself")
    # ASKED OF THE PROPERTY AND NOT OF THE SPELLING. This read "--incremental in fast and not in
    # full", which was true when the absence of a flag meant a full run. `--gate` has implied
    # incremental since 2026-08-13, so the same assertion would now pass for a `--full` that
    # quietly trusted every remembered answer, which is the one thing --full exists to refuse.
    s.check("--full" in full["gate"],
            "--full says so to the gate rather than relying on a flag it does not pass")
    s.check("--full" not in fast["gate"],
            "and the fast path takes the default, which is the remembered one")
    s.check(any("test.py" in x for x in fast["tests"]),
            "and the tests are the half that carries the proof")

    # A HALF THAT FAILS IS REPORTED AS FAILING. `_run` is what the driver reads its verdict from,
    # so a failing command has to arrive as a non-zero code and not as an exception.
    out = {}
    cycle._run("x", [sys.executable, "-c", "import sys; sys.exit(3)"], out)
    s.eq(out["x"][0], 3, "a failing half comes back with its exit code")
    cycle._run("y", [sys.executable, "-c", "print('fine')"], out)
    s.eq(out["y"][0], 0, "and a passing one with zero")
    s.check(out["y"][1].strip() == "fine", "its output is kept rather than thrown away")

    # A CACHE-FREE RUN STILL HAS ITS INPUTS. The published store is what the persistence check
    # compares with; set aside with the answers, the weekly run failed saying no comparison was made.
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        cache = pathlib.Path(d, "cache")
        cache.mkdir()
        (cache / "checks.json").write_text("{}")
        (cache / "published-store.sqlite").write_bytes(b"store")
        moved = cycle.set_aside(cache)
        s.eq(moved, pathlib.Path(d, "cache.set-aside"), "the cache goes aside beside itself")
        s.check(not (cache / "checks.json").exists() and (moved / "checks.json").exists(),
                "a worked-out answer is set aside and not used")
        s.eq((cache / "published-store.sqlite").read_bytes(), b"store",
             "the published store stays where the check reads it")
        s.check((moved / "published-store.sqlite").exists(), "and a copy stays with the rest")
        s.eq(cycle.set_aside(pathlib.Path(d, "absent")), None, "no cache, nothing to set aside")


    # THE PUSH HOOK RUNS THE CYCLE WHERE THE STORE IS. It asked for data/build/series.json after the
    # build stopped writing that, so pushes ran the tests and never the gate. The hook's own lines
    # are run here, over stand-ins that say they were called and fail when told to.
    import os
    import subprocess
    import relational
    hook = (relational.ROOT / ".githooks" / "pre-push").read_text(encoding="utf-8")
    gate = hook[hook.index("# ── Data gate"):]
    stub = ('#!/usr/bin/env python3\nimport os, sys\n'
            'me = " ".join([os.path.basename(sys.argv[0]), *sys.argv[1:]])\n'
            'open("called", "a").write(me + "\\n")\n'
            'sys.exit(me == os.environ["FAILS"])\n')
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        subprocess.run(["git", "init", "-q", d], check=True)
        for name in ("cycle.py", "test.py"):
            (root / name).write_text(stub)
            (root / name).chmod(0o755)
        store = root / relational.DB.relative_to(relational.ROOT)

        def push(fails=""):
            (root / "called").write_text("")
            rc = subprocess.run(["bash", "-c", gate], cwd=d, capture_output=True,
                                env=dict(os.environ, FAILS=fails)).returncode
            return rc, (root / "called").read_text().split("\n")[:-1]

        s.eq(push(), (0, ["test.py", "test.py --canary"]), "with no store the tests run alone")
        s.eq(push("test.py")[0], 1, "and a failing test refuses the push")
        store.parent.mkdir()
        store.write_bytes(b"")
        s.eq(push(), (0, ["cycle.py", "test.py --canary"]), "with one the cycle runs")
        s.eq(push(), (0, ["cycle.py", "test.py --canary"]), "and runs again on the next push")
        s.eq(push("cycle.py")[0], 1, "a cycle saying no refuses the push")
        s.eq(push("test.py --canary")[0], 1, "and so does a suite that cannot fail")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "cycle"))
