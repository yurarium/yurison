#!/usr/bin/env python3
"""Run a stage's adapters concurrently, one host apiece, and report what each did.

WHY THIS EXISTS. Stage A ran eleven adapter invocations strictly one after another, and each one
addresses a different publisher. Measured on the only CI run that completed the stage, it took
2,285 seconds, of which the great majority is `time.sleep`: every adapter pauses between its own
requests, and while it sleeps the other ten wait for it.

The pause is a courtesy owed to a SERVER. Two adapters reading different publishers have no reason
to queue behind each other, and each still walks its own host serially at its own rate, so no
publisher sees traffic any faster than before. The stage now takes as long as its slowest adapter
rather than the sum of all of them.

WHY NOT A GITHUB ACTIONS MATRIX. Eleven jobs would parallelise the same way and bill eleven
job-minutes, because Actions rounds every job up to a whole minute. One job with eleven concurrent
children bills once. With the schedule off and minutes metered, that decides it.

WHY A MANIFEST. The commands used to live inline in the workflow, where they could not be run by
hand in the form CI uses, and where a shell `|| true` hid which of them had failed. The manifest is
diffable, runnable locally, and names each command so the report can say which one broke.
"""
import argparse
import concurrent.futures
import pathlib
import re
import sys
import time

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import childproc  # noqa: E402


def expand(argv, subs):
    out = []
    for a in argv:
        for k, v in subs.items():
            a = a.replace("{" + k + "}", v)
        out.append(a)
    return out


#: How long one command may run before it is stopped and recorded as failed. Long enough for the
#: slowest adapter on a good night (render-releases, about 25 minutes), short of a step's limit.
DEFAULT_TIMEOUT_MINUTES = 40


#: A failure that says "not now": the network or a busy host, seen in the last lines of what a
#: command printed. An adapter mostly catches these itself. What reaches here is the one it did
#: not, such as a body cut short, which ends a pass over forty sites for one site's connection.
TRANSIENT = re.compile(
    r"timed? ?out|temporary failure|name resolution|connection (?:reset|refused|aborted)"
    r"|remote end closed|incompleteread|ssl[:.]|network is unreachable"
    r"|http(?: error)? (?:429|50[0234])\b", re.I)

#: Seconds to wait before asking again, so a host that was busy has a moment.
AGAIN_AFTER = 60


def transient(rc, text):
    """Whether a failed command is worth one more try. Not one stopped at its limit, which has had
    its time, nor one that refused to write on what it read, which reads the same again."""
    tail = "\n".join((text or "").strip().splitlines()[-3:])
    return rc not in (0, 124) and "HEALTH" not in tail and bool(TRANSIENT.search(tail))


def run_one(cmd, subs, dry=False, ends=None):
    argv = [sys.executable] + expand(cmd["argv"], subs)
    if dry:
        return cmd["id"], 0, 0, " ".join(argv[1:]), ""
    t0 = time.time()
    # A COMMAND THAT HANGS IS ONE COMMAND'S FAILURE. With no limit here, a browser adapter stuck
    # on a page ran into the workflow step's own timeout, which killed the step, stopped the job
    # before the compile, and published nothing that night. `timeout_minutes` on a command sets
    # its limit, and a timed-out command is recorded as failed like any other.
    limit = float(cmd.get("timeout_minutes") or DEFAULT_TIMEOUT_MINUTES) * 60
    # AND THE STAGE'S OWN LIMIT, `--minutes`. Several commands each within theirs can together
    # outlast the job, which is then stopped before it publishes. What is left when the stage's
    # time is up is recorded as not run, and its last capture stands.
    if ends is not None:
        limit = min(limit, ends - t0)
        if limit < 1:
            return cmd["id"], 124, 0, "", "not started: the stage's time had run out"
    rc, out, err = childproc.run(argv, limit=limit, cwd=ROOT)
    if rc == 124:
        err = f"{err}\nstopped after {limit / 60:.3g} minute(s): the command did not finish"
    return cmd["id"], rc, round(time.time() - t0), _both_ends(out), _both_ends(err)


def _both_ends(s, keep=1500):
    """The output, or its two ends with a line saying what was dropped between them.

    THE TAIL ALONE HID THE START OF EVERY CHATTY ADAPTER. This kept the last 1,500 characters while
    the comment below claimed the output was printed whole, so `gigaviewer-platform-feeds` began
    mid-sentence and a reader could not tell that from an adapter that starts abruptly. A traceback's
    CAUSE is at the top and its type is at the bottom, so keeping one end is the wrong half half the
    time; this keeps both and says how much is missing.
    """
    s = s or ""
    if len(s) <= keep * 2:
        return s
    dropped = len(s) - keep * 2
    return f"{s[:keep]}\n… {dropped} character(s) dropped from the middle …\n{s[-keep:]}"


def due(cmds, today, ledger_path):
    """The commands to run today: every one without `every_days`, and those whose last success,
    per the ledger, is at least that many days old or never happened."""
    import datetime
    p = pathlib.Path(ledger_path) if ledger_path else None
    sources = ((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("sources") or {}) \
        if p and p.exists() else {}
    out = []
    for c in cmds:
        every = c.get("every_days")
        last = str((sources.get(c["id"]) or {}).get("last_ok") or "")
        if every and last:
            try:
                age = (datetime.date.fromisoformat(today[:10])
                       - datetime.date.fromisoformat(last[:10])).days
            except ValueError:
                age = every
            if age < every:
                continue
        out.append(c)
    return out


def outcome(cid, rc, secs, text, cmd):
    """One command's result as `runhealth.py` reads it: its id, whether it worked, and why not."""
    lines = [l for l in (text or "").strip().splitlines() if l.strip()]
    return {"id": cid, "ok": rc == 0, "rc": rc, "seconds": secs,
            "optional": bool(cmd.get("optional")),
            "error": (lines[-1][:300] if lines else "") if rc != 0 else ""}


def write_report(path, stage, outcomes):
    """Append this stage's outcomes to the run's report, one file across every stage.

    WHOLE OR NOT AT ALL, since a stage stopped at its step's limit while writing left half a report,
    and every later step that adds to it failed on reading that. One found torn is begun again, and
    says so.
    """
    import json
    import os
    p = pathlib.Path(path)
    try:
        got = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    except ValueError:
        got = [{"id": "report:torn", "ok": False, "stage": "report",
                "error": "the run's report was cut short, and what it held is lost"}]
    got += [dict(o, stage=stage) for o in outcomes]
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".part")
    tmp.write_text(json.dumps(got, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def shown(line):
    """One line of a command's output as the log carries it. A WARNING STANDS AT THE START OF ITS LINE,
    the only place GitHub reads one, so what a command warns of is on the run's page."""
    return line if line.startswith("::warning") else f"       | {line}"


def run_turn(cmds, workers, subs, dry, ends, rows, outcomes, again):
    """Run `cmds`, adding each result to `rows` and `outcomes`. One worth another try goes on
    `again` instead, or, where `again` is None, is final."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(run_one, c, subs, dry, ends): c for c in cmds}
        for f in concurrent.futures.as_completed(futs):
            cid, rc, secs, out, err = f.result()
            print(f"  {'ok  ' if rc == 0 else 'FAIL'} {cid:26} {secs:5}s", flush=True)
            # Output is printed WHOLE and unfiltered. Piping build output through grep has swallowed
            # a traceback three times in this project (STANDING-INSTRUCTIONS §1).
            if out.strip():
                print("\n".join(shown(l) for l in out.strip().splitlines()), flush=True)
            # To STDOUT, not stderr. A CI log, a background capture or a pipe routinely keeps
            # one stream and drops the other, and the whole point of this driver is that a failing
            # adapter is visible rather than swallowed. Writing the reason somewhere it can be
            # separated from its own heading is the same mistake in a new place.
            if rc != 0 and err.strip():
                print("\n".join(f"       ! {l}" for l in err.strip().splitlines()), flush=True)
            if (again is not None and transient(rc, err or out)
                    and (ends is None or ends - time.time() > 2 * AGAIN_AFTER)):
                again.append(futs[f])
                continue
            rows.append((cid, rc, secs))
            outcomes.append(outcome(cid, rc, secs, err or out, futs[f]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("--retrieved", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--minutes", type=float, default=None,
                    help="how long the whole stage may take; what has not run by then is recorded "
                         "as failed")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report", default=None,
                    help="append each command's outcome to this JSON file, for runhealth.py")
    ap.add_argument("--ledger", default=str(ROOT / "data" / "ledger" / "source-health.yaml"),
                    help="when each command last worked, for commands with `every_days`")
    a = ap.parse_args()

    spec = yaml.safe_load(pathlib.Path(a.manifest).read_text())
    cmds = [c for c in spec["commands"] if not a.only or c["id"] in a.only]
    subs = {"R": a.retrieved, "CACHE": a.cache}
    # A COMMAND WITH A CADENCE RUNS WHEN IT IS DUE, not every run. Weekly producers sit in the same
    # manifests as the rest, so they share the outcome record and the failure issues; the ledger
    # `runhealth.py` keeps is what says when each last worked.
    held, cmds = cmds, due(cmds, a.retrieved, a.ledger)
    for c in held:
        if c not in cmds:
            print(f"  wait {c['id']:26} next due {c.get('every_days')} day(s) after its last success")
    # IN ORDER WHERE A MANIFEST SAYS SO. Stage 0's candidate list is merged from what the passes
    # before it wrote, and Stage C renders the targets its first command derives, so those stages
    # run one command at a time; a manifest of independent hosts runs them side by side.
    workers = 1 if spec.get("sequential") else a.workers

    t0 = time.time()
    ends = t0 + a.minutes * 60 if a.minutes else None
    rows, outcomes = [], []
    # THE REPORT IS WRITTEN HOWEVER THIS ENDS. It was written at the very end, so a stage that
    # raised part-way left no report, and runhealth read every source in it as "not run this time":
    # no count moved and no issue opened. A command that never finished is a failure here.
    try:
        again = []
        for turn, todo in (("first", cmds), ("second", again)):
            if turn == "second":
                # ONE MORE TRY FOR WHAT A NETWORK FAULT STOPPED, once everything else has run. The
                # pages it had read are cached, so it asks only for what it was missing.
                if not todo:
                    break
                print(f"  again in {AGAIN_AFTER}s, after a network fault: "
                      f"{', '.join(c['id'] for c in todo)}", flush=True)
                time.sleep(AGAIN_AFTER)
            run_turn(todo, workers, subs, a.dry_run, ends, rows, outcomes,
                     again if turn == "first" else None)
    finally:
        if a.report:
            done = {o["id"] for o in outcomes}
            unfinished = [dict(outcome(c["id"], None, 0,
                                       "the stage stopped before this command finished", c),
                               ok=False)
                          for c in cmds if c["id"] not in done]
            write_report(a.report, pathlib.Path(a.manifest).stem, outcomes + unfinished)

    total = max(round(time.time() - t0), 1)
    serial = sum(s for _, _, s in rows)
    failed = [c for c, rc, _ in rows if rc != 0]
    required_failed = [c for c in failed
                       if not next(x for x in cmds if x["id"] == c).get("optional")]
    print(f"\n{len(rows)} commands in {total}s wall; {serial}s if run one after another "
          f"({serial / total:.1f}x)")
    if failed:
        print(f"failed ({len(failed)}): {', '.join(sorted(failed))}")
        # SAID WHERE A RUNNER WILL SHOW IT. A failing adapter that only appears halfway down a log
        # is a failing adapter nobody reads about, and every command in this manifest is optional,
        # so the step itself goes green.
        for c in sorted(failed):
            print(f"::warning title=adapter failed::{c} wrote nothing this run")
    # AN ADAPTER FAILING MUST NOT COST THE NIGHT AND MUST NOT BE SILENT, which are different
    # things and were confused here. `optional` stops a failure from ending the RUN, and the
    # workflow's `continue-on-error` is what carries the night's data to the compile and the
    # publish; what this returns is whether anything failed AT ALL, so the step goes red and the
    # job's last step can fail it after the data is out. The comment in `update.yml` has described
    # this behaviour since it was written, while every command in the manifest was marked optional
    # and nothing could ever return 1.
    if required_failed:
        print(f"REQUIRED command(s) failed: {', '.join(required_failed)}")
    # AN OPTIONAL COMMAND FAILING IS A RECORDED OUTCOME, NOT A FAILED STEP, ruled by the owner on
    # 2026-10-15: a run should succeed whenever it could do its work, and a source that is down is
    # collected by `runhealth.py` and raised as an issue when it stays down. Only a required command
    # failing fails the step, which is an unexpected failure rather than a source's bad day.
    return 1 if required_failed else 0


if __name__ == "__main__":
    sys.exit(main())
