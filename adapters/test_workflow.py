#!/usr/bin/env python3
"""The update workflow: its limits add up, and only what must can stop it before the publish.

COVERS = ['adapters/retry.sh', 'adapters/push.sh', '.github/workflows/update.yml']

A workflow is only run on the runner, so what can be asked of one here is its shape. The two faults
this holds it to are the two that lost whole runs: a job stopped at its own limit before the publish
(2026-10-20 and 2026-10-27), and an auxiliary step whose failure ended the job (four times on
2026-09-18 and 2026-09-25).
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit

ROOT = pathlib.Path(__file__).resolve().parents[1]
#: THE STEPS THAT MAY STOP A RUN: setting up, the compile, and getting what it made off the runner.
MAY_FAIL = {"Install what the pipeline needs", "Record the start", "Confirm a browser is present",
            "Set the retrieval date once, for every adapter", "Compile", "Keep what the compile left",
            "Assert the commit identity", "Commit the sources and the build", "Push",
            "Keep the store as the compile left it", "Is there room for the naming",
            "Put the compile's store back unless the names landed", "Publish the store"}


def steps():
    doc = yaml.safe_load((ROOT / ".github" / "workflows" / "update.yml").read_text(encoding="utf-8"))
    return doc["jobs"]["update"], doc["jobs"]["update"]["steps"]


def cannot_stop(step):
    """Whether a step's failure leaves the job going: said to, or every command in it guarded."""
    if step.get("continue-on-error") is True:
        return True
    run = step.get("run") or ""
    lines = re.sub(r"\\\n\s*", " ", run)
    lines = re.sub(r"cat > \S+ <<'PY'.*?\nPY\n", "", lines, flags=re.S)
    cmds = [l.strip() for l in lines.splitlines() if l.strip() and not l.strip().startswith("#")]
    return bool(cmds) and all(c.startswith("python3 adapters/guarded.py run --id ") for c in cmds)


def text_of(all_steps, name):
    return next(x["run"] for x in all_steps if str(x.get("name")).startswith(name))


def main(s):
    job, all_steps = steps()
    named = [x for x in all_steps if "uses" not in x or x.get("name")]
    s.eq([x.get("name") or x.get("run") for x in named if not x.get("timeout-minutes")], [],
         "every step has a limit of its own")
    at = next(i for i, x in enumerate(all_steps) if x.get("id") == "publish")
    before = [x for x in all_steps[:at + 1] if x.get("id") != "naming"]
    total = sum(x.get("timeout-minutes") or 5 for x in before)
    s.check(total <= job["timeout-minutes"],
            f"the steps up to the publish fit in the job even if each takes all of its limit: "
            f"{total} of {job['timeout-minutes']} minutes")
    s.check(job["timeout-minutes"] <= 360, "and the job fits in the six hours GitHub allows")
    s.eq([x["name"] for x in before if x.get("name") and x["name"] not in MAY_FAIL
          and not cannot_stop(x)], [], "no other step before the publish can stop the run")
    s.eq(sorted(MAY_FAIL - {x.get("name") for x in before}), [], "and each that may is still a step")

    naming = next(x for x in all_steps if x.get("id") == "naming")
    room = int(re.search(r"\+ (\d+) \* 60", (all_steps[0]["run"])).group(1))
    after = sum(x.get("timeout-minutes") or 5
                for x in all_steps[all_steps.index(naming):at + 1])
    s.check(room + after <= job["timeout-minutes"], "naming starts only where it and the publish fit")
    s.check("steps.room.outputs.yes" in naming["if"], "and it asks")

    # A STAGE STOPS ITSELF BEFORE ITS STEP IS STOPPED, so its report is written and nothing it
    # started goes on writing.
    for x in all_steps:
        run = x.get("run") or ""
        if "run_stage.py" in run or ("guarded.py run" in run and "--minutes" in run):
            inner = sum(float(m) for m in re.findall(r"--minutes (\d+)", run))
            s.check(inner and inner < x["timeout-minutes"], f"{x['name']}: its own limit comes first")

    # NOTHING IS COMMITTED THAT HAS NOT COMPILED, since the commit is what every later run falls back
    # to. The captures the stages after the compile write are guarded, then compiled, then committed.
    order = [x.get("name") for x in all_steps]
    late = ["Keep what the compile left", "Ask the shops what the compile leaves open", "Weekly print intake",
            "Set back any capture the later stages broke", "Compile what the print intake brought in",
            "Mint the print works the shelves admitted", "Mint identifiers for new credits",
            "Compile again, if anything was named or captured since", "Commit the sources and the build"]
    s.eq(sorted(late, key=order.index), late, "each comes after what it is about")
    second = next(x["run"] for x in all_steps if x.get("name") == late[-2])
    intake = next(x["run"] for x in all_steps if x.get("name") == late[4])
    s.check("salvage.since" in intake and '"--since", kept' in intake and "guarded.keep(" in intake and "except OSError" in intake
            and all(x.count("data/build/awaiting-identifier.json") == n for x, n in
                    ((intake, 2), (all_steps[order.index(late[0])]["run"], 1))),
            "a book the intake brought in is compiled before the identifiers are given out")
    s.check("salvage.since" in second and '"--since", kept' in second,
            "a capture written since the first compile is compiled, and set back if it breaks it")
    s.check(re.search(r"--restore [^\n]*data/source data/coverage data/queue", second)
            and all(d in all_steps[order.index(late[0])]["run"] for d in ("data/source", "data/coverage", "data/queue")),
            "and where none is to blame the captures go back with the names")
    s.check("steps.publish.outcome == 'success' && 'no'" in text_of(all_steps, "Say so where the store"),
            "a release that could not be made is told of as a held one is")

    # A PIPE HIDES A FAILURE under the runner's default shell, which sets no `pipefail`.
    s.eq([x.get("name") for x in all_steps if "| tee \"$RUNNER_TEMP" in (x.get("run") or "")], [],
         "no step's own command is piped away from its exit status")
    text = (ROOT / ".github/workflows/update.yml").read_text(encoding="utf-8")
    s.check("runhealth.py notice" in text.split("id: told")[1],
            "a held publish and an unreachable consumer are raised, not only warned of")

    retry(s)
    push(s)


def retry(s):
    with tempfile.TemporaryDirectory() as d:
        n = pathlib.Path(d, "n")

        def go(fail):
            n.write_text("0")
            code = (f"import pathlib,sys; p=pathlib.Path({str(n)!r}); c=int(p.read_text())+1; "
                    f"p.write_text(str(c)); sys.exit(7 if c <= {fail} else 0)")
            r = subprocess.run([str(ROOT / "adapters/retry.sh"), sys.executable, "-c", code],
                               capture_output=True, env=dict(os.environ, RETRY_WAITS="0 0"))
            return r.returncode, int(n.read_text())
        s.eq([go(0), go(1), go(9)], [(0, 1), (0, 2), (7, 3)],
             "a command is run until it works, and its own status is the answer where it never does")


def push(s):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)

        def git(where, *a):
            return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                  cwd=d / where, capture_output=True, text=True, check=True).stdout
        for n in ("far", "run", "person"):
            (d / n).mkdir()
        git("far", "init", "-q", "--bare", "-b", "main")
        git("run", "init", "-q", "-b", "main")
        git("run", "remote", "add", "origin", str(d / "far"))
        for f in ("data", "code"):
            (d / "run" / f).write_text("0\n")
        git("run", "add", ".")
        git("run", "commit", "-qm", "0")
        git("run", "push", "-q", "origin", "main")
        git("person", "clone", "-q", str(d / "far"), ".")
        for f in ("data", "code"):
            (d / "person" / f).write_text("person\n")
        git("person", "commit", "-qam", "person")
        git("person", "push", "-q", "origin", "HEAD:main")
        (d / "run" / "data").write_text("run\n")
        git("run", "commit", "-qam", "run")
        env = dict(os.environ, RETRY_WAITS="0 0", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

        def go():
            return subprocess.run([str(ROOT / "adapters/push.sh")], cwd=d / "run", env=env,
                                  capture_output=True, text=True)
        r = go()
        s.eq(r.returncode, 0, f"a push somebody was ahead of is rebased and made {r.stderr[-300:]}")
        s.eq([git("far", "show", f"main:{f}") for f in ("data", "code")], ["run\n", "person\n"],
             "with the run's own data and the person's code")
        # THE BRANCH CHECKED OUT, so a run dispatched on another one does not land it on main.
        git("run", "checkout", "-qb", "trial")
        (d / "run" / "code").write_text("trial\n")
        git("run", "commit", "-qam", "trial")
        s.eq((go().returncode, git("far", "show", "trial:code"), git("far", "show", "main:code")),
             (0, "trial\n", "person\n"), "another branch is pushed as itself and main is left")
        git("run", "checkout", "-q", "main")
        (d / "far").rename(d / "away")
        (d / "run" / "data").write_text("later\n")
        git("run", "commit", "-qam", "later")
        r = go()
        s.check(r.returncode != 0 and "did not reach" in r.stdout, "a host that is not there is a failure")
        s.eq(r.stderr.count("does not appear to be a git repository") // 2, 3, "after every try")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "workflow"))
