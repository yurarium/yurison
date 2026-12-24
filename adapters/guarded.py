#!/usr/bin/env python3
"""Run one step of the update whose failure must not cost the publish, and undo it if it fails.

WHY THIS EXISTS. Between the compile and the publish the update runs a dozen steps that add to a
corpus already fit to publish: minting identifiers, naming, measuring, recording. Each was a plain
workflow step, so any of them raising stopped the job and withheld every platform's updates, and
the runner went away with the captures. The owner's policy (docs/LAUNCH-PLAN.md section 3) is that
a run goes red only where the store will not build or publish.

WHAT IT DOES. The command runs under a time limit. Where it fails, the paths it may have half
written are put back as they stood, the failure goes in the run's report under `--id`, where
`runhealth.py` counts it and raises an issue if it persists, and this exits 0.

IT ALSO KEEPS THE EXIT STATUS. Two of these steps ended `| tee file` under the runner's default
shell, which has no `pipefail`, so an induction that raised read as a success and said nothing.

    guarded.py run --id mint --report R.json --restore data/identity -- python3 adapters/naming/mint.py
    guarded.py keep DIR PATH...          # copy paths aside, for a later `run --back-to DIR`
"""
import argparse
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import childproc  # noqa: E402
import run_stage  # noqa: E402

MISSING = ".missing"


def keep(paths, into, root="."):
    """Copy each path under `into`, noting one that is not there so `put_back` can remove it.

    THE COPY THERE IS REPLACED ONLY BY A WHOLE ONE. It is what a failed step goes back to, and one
    cut off by a full disk would have put back a tree with most of its files missing.
    """
    done = pathlib.Path(into)
    into = pathlib.Path(f"{done}.partial")
    shutil.rmtree(into, ignore_errors=True)
    try:
        _copy(paths, into, root)
    except BaseException:
        shutil.rmtree(into, ignore_errors=True)
        raise
    # SET ASIDE AND NOT REMOVED FIRST, so there is a whole copy at every moment.
    old = pathlib.Path(f"{done}.old")
    shutil.rmtree(old, ignore_errors=True)
    if done.exists():
        done.rename(old)
    into.rename(done)
    shutil.rmtree(old, ignore_errors=True)


def _copy(paths, into, root):
    into.mkdir(parents=True, exist_ok=True)
    for p in paths:
        src, dst = pathlib.Path(root) / p, into / p
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst)
        elif src.exists():
            shutil.copy2(src, dst)
        else:
            dst.with_name(dst.name + MISSING).touch()


def put_back(paths, kept, root="."):
    """Make each path what `keep` copied. A path `keep` never saw is left alone."""
    kept = pathlib.Path(kept)
    for p in paths:
        src, dst = kept / p, pathlib.Path(root) / p
        gone = src.with_name(src.name + MISSING).exists()
        if not src.exists() and not gone:
            continue
        if dst.is_dir():
            shutil.rmtree(dst)
        else:
            dst.unlink(missing_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst)
        elif src.exists():
            shutil.copy2(src, dst)


def guard(sid, argv, report=None, restore=(), back_to=None, minutes=None, root="."):
    """`(ok, output)` for one command, with its outcome reported and its paths put back if it failed."""
    with tempfile.TemporaryDirectory() as d:
        if back_to is None and restore:
            keep(restore, d, root)
        try:
            rc, out, _ = childproc.run(argv, limit=minutes * 60 if minutes else None, cwd=root,
                                       merge=True)
        except OSError as e:
            rc, out = 127, f"the command could not be started: {e}\n"
        if rc != 0 and restore:
            put_back(restore, back_to or d, root)
    if rc == 124 and minutes:
        out += f"\nstopped after {minutes:g} minute(s): the command did not finish"
    if report:
        run_stage.write_report(report, "update", [run_stage.outcome(sid, rc, 0, out, {})])
    return rc == 0, out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keep")
    k.add_argument("into")
    k.add_argument("paths", nargs="+")
    r = sub.add_parser("run")
    r.add_argument("--id", required=True)
    r.add_argument("--report", default=None)
    r.add_argument("--restore", nargs="*", default=[])
    r.add_argument("--back-to", default=None, help="a directory `keep` wrote, instead of the paths "
                                                   "as they stand now")
    r.add_argument("--minutes", type=float, default=None)
    r.add_argument("--summary", default=None, help="add the output to the run's summary, so headed")
    r.add_argument("--hide", default=None, help="leave lines holding this out of the summary")
    r.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    if a.cmd == "keep":
        keep(a.paths, a.into)
        return 0
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        ap.error("no command to run")
    ok, out = guard(a.id, command, a.report, a.restore, a.back_to, a.minutes)
    print(out, end="" if out.endswith("\n") else "\n")
    if not ok:
        back = f"; {', '.join(a.restore)} put back as it stood" if a.restore else ""
        print(f"::warning title=step failed::{a.id} failed and the run goes on without it{back}")
    if a.summary and os.environ.get("GITHUB_STEP_SUMMARY"):
        if a.hide:
            out = "\n".join(l for l in out.splitlines() if a.hide not in l)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(f"### {a.summary}\n\n```\n{out[-20000:]}\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
