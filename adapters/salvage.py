#!/usr/bin/env python3
"""Compile, and where today's captures break the compile, set back the producer that broke it.

WHY THIS EXISTS. An adapter may write a file that parses and that the compiler cannot read: a title
of null, a date in a new shape. That stopped the compile, and with it every other platform's
updates, on every run until somebody fixed it. The owner's rule is to quarantine the offending
source and publish the rest (docs/LAUNCH-PLAN.md).

HOW IT FINDS THE SOURCE. The compile is tried with none of today's captures. Where that fails too,
the fault is in the code or the committed tree and this exits with the compile's own status: that
is the one failure that should stop a run. Where it succeeds, the producers are added back by
halves, and one that breaks the compile alone is set back to its last commit. A producer the time
did not allow a trial of is set back too, since an untried capture may be the one.

A GOOD RUN COSTS NOTHING: the first compile succeeds and nothing else happens.

TWICE A RUN. The stages after the first compile write captures too, and the commit carries them to
the next run, whose baseline is the commit. One that broke the compile would then be blamed on the
committed tree, by every run, until a person removed it. So the second compile is asked the same
way, `--since` the copy `guarded.py keep` made of what the first one read.

    salvage.py --report R.json --minutes 25 -- python3 build.py --unattended
    salvage.py --report R.json --minutes 15 --since DIR -- python3 build.py --unattended
"""
import argparse
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import captureguard  # noqa: E402
import childproc  # noqa: E402
import guarded  # noqa: E402
import producers  # noqa: E402
import run_stage  # noqa: E402

#: What a compile writes. Each trial starts from these as they stood, so none reads another's.
WRITES = ("data/names", "data/identity", "data/ledger", "data/state", "data/relational.db")


def admit(units, works, spent):
    """`(good, bad)`: the units that compile together, and those that do not or were not tried.

    `works(units)` compiles with exactly those units; `spent()` is true when no more may be tried.
    """
    good, bad = [], []

    def add(group):
        if not group:
            return
        if spent():
            bad.extend(group)
            return
        if works(good + group):
            good.extend(group)
        elif len(group) == 1:
            bad.extend(group)
        else:
            add(group[:len(group) // 2])
            add(group[len(group) // 2:])

    half = len(units) // 2                      # the whole is known to fail
    if half:
        add(units[:half])
        add(units[half:])
    else:
        bad.extend(units)
    return good, bad


def since(root, kept):
    """`(changed, base)`: every capture that differs from the copy under `kept`, and what it was
    there, None for one that was not."""
    root, kept = pathlib.Path(root), pathlib.Path(kept)
    names = set()
    for top in (root, kept):
        for d in producers.DIRS:
            names |= {str(f.relative_to(top)) for f in (top / d).rglob("*") if f.is_file()}
    read = lambda f: f.read_bytes() if f.exists() else None                     # noqa: E731
    base = {p: read(kept / p) for p in sorted(names)}
    return [p for p in base if read(root / p) != base[p]], base


def from_commit(root):
    """The same, for what this run changed since the last commit."""
    tracked, new = captureguard.changed(root)
    return tracked + new, {p: captureguard._git(root, "show", f"HEAD:{p}") for p in tracked}


def salvage(root, compile_, minutes, clock=time.monotonic, changed=from_commit):
    """`(ok, {producer: [paths]} set back, output)` after compiling, by whatever it took.

    `compile_(seconds)` compiles within that long. The first may have a quarter of the whole. Once
    the compile without these captures has worked, a trial may have twice what that took, so one
    that hangs is known for it soon enough to go on looking for what hangs it.
    """
    root = pathlib.Path(root)
    start, whole = clock(), minutes * 60
    usual = [whole / 8]
    left = lambda: max(min(2 * usual[0], whole - (clock() - start)), 1)         # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        guarded.keep(WRITES, d, root)
        ok, first = compile_(left())
        if ok:
            return True, {}, first
        print(first, flush=True)
        paths, base = changed(root)
        today = {p: (root / p).read_bytes() if (root / p).exists() else None for p in paths}
        entries = producers.load()
        units = {}
        for p in sorted(today):
            units.setdefault((producers.entry(p, entries) or {}).get("producer") or p, []).append(p)
        last = {}

        def works(chosen):
            keep = {p for u in chosen for p in units[u]}
            for p in today:
                data = today[p] if p in keep else base.get(p)
                f = root / p
                if data is None:
                    f.unlink(missing_ok=True)
                else:
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(data)
            guarded.put_back(WRITES, d, root)
            t = clock()
            got, out = compile_(left())
            # HOW LONG ONE THAT WORKS TAKES, and only that: one that fails may stop early, and one
            # that hangs takes whatever it is given.
            if got:
                usual[0] = clock() - t if not chosen else max(usual[0], clock() - t)
            last.update(chosen=list(chosen), ok=got, out=out)
            print(f"salvage: {len(chosen)} of {len(units)} producer(s): "
                  f"{'compiles' if got else 'does not compile'}", flush=True)
            return got

        # ROOM FOR A TRIAL THAT HANGS AND ONE MORE THAT WORKS, because the last trial may be a failed
        # one and what is published has to be compiled from what was admitted.
        spent = lambda: clock() - start + 3.5 * usual[0] > whole                # noqa: E731
        if not units or not works([]):
            works(list(units))
            return False, {}, first
        good, bad = admit(list(units), works, spent)
        if last["chosen"] != good or not last["ok"]:
            if not works(good):
                return False, {}, last["out"]
        return True, {u: units[u] for u in bad}, last["out"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", default=None)
    ap.add_argument("--minutes", type=float, default=25)
    ap.add_argument("--since", default=None, help="a directory `guarded.py keep` wrote, to set a "
                                                  "capture back to instead of the last commit")
    ap.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    command = a.command[1:] if a.command[:1] == ["--"] else a.command

    def compile_(seconds):
        rc, out, _ = childproc.run(command, limit=seconds, merge=True)
        return rc == 0, out + (f"\nstopped after {seconds:.0f}s: the compile did not finish\n"
                               if rc == 124 else "")

    entries, known = producers.load(), captureguard.known_commands(".")
    ok, bad, out = salvage(".", compile_, a.minutes,
                           changed=(lambda root: since(root, a.since)) if a.since else from_commit)
    print(out)
    if not ok:
        print("::error title=compile failed::it does not compile without these captures either, "
              "so no source is at fault")
        # WHOEVER CALLED THIS WITH `--since` PUTS THE CAPTURES BACK, so what wrote them did not
        # succeed after all: a weekly intake would otherwise be lost and not asked for again for a week.
        if a.since and a.report:
            lost = {c: p for p in since(".", a.since)[0]
                    for c in captureguard.commands(p, known, entries, every=True)}
            run_stage.write_report(a.report, "captures", [
                {"id": c, "ok": False, "error": f"{p} was put back, because the compile after it failed "
                                                "for a reason that is not a capture's"}
                for c, p in sorted(lost.items())])
        return 1
    why = "the compile fails with today's capture and succeeds without it"
    failed = {}
    for u, paths in bad.items():
        print(f"::warning title=capture set back::{u}: {why}")
        for p in paths:
            for c in captureguard.commands(p, known, entries):
                failed.setdefault(c, f"{p} was set back: {why}")
    if a.report and failed:
        run_stage.write_report(a.report, "captures", [
            {"id": c, "ok": False, "error": e} for c, e in sorted(failed.items())])
    return 0


if __name__ == "__main__":
    sys.exit(main())
