#!/usr/bin/env python3
"""Set back a capture this run broke, before the compile reads it.

WHAT IT CATCHES. Every adapter refuses to write below its own floor and carries what it did not
reach, and two faults get past both. A command stopped at its time limit part-way through writing
leaves a file that does not parse, and the compile opens each capture directly, so one such file
stops the build for every platform. And a template that moves can yield well-formed works holding a
fraction of their chapters, above the adapter's floor, which overwrites a good capture:
`ledger.py` reports that shape after the compile has published it.

THE RULE. A changed file that does not parse, or was deleted, is set back to the last committed
capture. So is one under data/source holding under half the rows or chapters it held, where it held
at least `FLOOR`. No capture in the sixty update runs to 2026-12-23 fell by even three tenths.

THE COMMAND THAT WROTE IT IS RECORDED AS FAILED, though it exited 0, so it is asked again next run
whatever its cadence, and an issue opens if it goes on. A fall that is real, a platform closing its
back catalogue, stays set back until a person commits the smaller capture: REQUIREMENTS §4 says a
refresh may not remove, and the last commit is the baseline.

    captureguard.py --report R.json
"""
import argparse
import fnmatch
import json
import pathlib
import subprocess
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import producers  # noqa: E402
import run_stage  # noqa: E402

FLOOR = 20
SHARE = 0.5
#: A file this much of its old size or more has not lost half its rows, so its old text is not read.
SIZE = 0.8
#: Queues and target lists drain by design; only a capture's fall means anything.
CAPTURES = "data/source/"
_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout


def changed(root):
    """`(tracked, new)`: the files under the registered directories that differ from the commit."""
    tracked = _git(root, "diff", "--name-only", "-z", "HEAD", "--", *producers.DIRS)
    new = _git(root, "ls-files", "-o", "-z", "--exclude-standard", "--", *producers.DIRS)
    return ([p for p in tracked.decode().split("\0") if p],
            [p for p in new.decode().split("\0") if p])


def parse(path, data):
    """The document, raising ValueError where it does not parse. A file of another kind is None."""
    text = data.decode("utf-8")
    if path.endswith((".yaml", ".yml")):
        try:
            return yaml.load(text, Loader=_LOADER)                              # noqa: S506
        except yaml.YAMLError as e:
            raise ValueError(str(e).splitlines()[0]) from e
    return json.loads(text) if path.endswith(".json") else None


def held(doc):
    """`(rows, chapters)` over every list a capture holds."""
    rows = chapters = 0
    for v in doc.values() if isinstance(doc, dict) else ():
        for w in v if isinstance(v, list) else ():
            if isinstance(w, dict):
                rows += 1
                chapters += len(w.get("chapters") or w.get("episodes") or [])
    return rows, chapters


def fault(path, before, after):
    """Why this file may not stand, or None. `before` is None for a new file."""
    if after is None:
        return "the file was deleted"
    try:
        doc = parse(path, after)
    except ValueError as e:                     # UnicodeDecodeError and JSONDecodeError are these
        return f"it does not parse: {e}"
    if before is None or not path.startswith(CAPTURES) or len(after) >= len(before) * SIZE:
        return None
    try:
        was = held(parse(path, before))
    except ValueError:
        return None
    now = held(doc)
    for name, w, n in zip(("rows", "chapters"), was, now):
        if w >= FLOOR and n < w * SHARE:
            return f"it fell from {w} {name} to {n}"
    return None


def commands(path, known, entries, every=False):
    """The ids of the commands that write `path`, among `known`, or the path where none is found.
    With `every`, each that may have, where nothing says which.

    A registry entry may name several commands with one pattern; the one whose id ends with the
    file's own platform is it, as `gigaviewer-series-feeds-comic-days` is for `comic-days-…`.
    """
    e = producers.entry(path, entries) or {}
    pattern = str(e.get("producer") or "").partition(":")[2]
    got = [k for k in known if pattern and fnmatch.fnmatchcase(k, pattern)]
    name = pathlib.PurePath(path).name
    stem = pattern.rstrip("*")
    exact = [k for k in got if k[len(stem):].strip("-")
             and name.startswith(k[len(stem):].strip("-") + "-")]
    # ONE NAME WHERE NOTHING SAYS WHICH, as for the seven that write into data/source/madb: one
    # trouble is one issue, and it closes when that command next works.
    return exact or [k for k in got if k == stem] or sorted(got)[:None if every else 1] or [f"capture:{path}"]


def known_commands(root):
    out = []
    for f in sorted((pathlib.Path(root) / "adapters").glob("stage-*.yaml")):
        out += [c["id"] for c in yaml.safe_load(f.read_text(encoding="utf-8"))["commands"]]
    return out


def guard(root="."):
    """Set back every faulty file; `[(path, reason)]`."""
    root = pathlib.Path(root)
    tracked, new = changed(root)
    out = []
    for p in tracked + new:
        f = root / p
        before = _git(root, "show", f"HEAD:{p}") if p in set(tracked) else None
        why = fault(p, before, f.read_bytes() if f.exists() else None)
        if not why:
            continue
        if before is None:
            f.unlink()
        else:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(before)
        out.append((p, why))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", default=None)
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    got = guard(a.root)
    entries, known = producers.load(), known_commands(a.root)
    failed = {}
    for p, why in got:
        print(f"::warning title=capture set back::{p}: {why}; its last committed capture stands")
        for c in commands(p, known, entries):
            failed.setdefault(c, f"{p} was set back: {why}")
    if a.report and failed:
        run_stage.write_report(a.report, "captures", [
            {"id": c, "ok": False, "error": e} for c, e in sorted(failed.items())])
    print(f"{len(got)} capture(s) set back")
    return 0


if __name__ == "__main__":
    sys.exit(main())
