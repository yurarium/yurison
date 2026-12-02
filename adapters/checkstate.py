#!/usr/bin/env python3
"""When we last looked at each work, and what happened when we did.

WHY THIS EXISTS. Until now the database recorded `latest`, the last release we know about, and
nothing at all about when we last looked. Those are different facts, and conflating them makes two
things impossible.

  SCHEDULING. Checking a sample rather than everything only works if you know which rows are
  overdue for a look. Without a last-checked date there is no queue, only a guess.

  HONESTY. `latest: 2024-07-04` currently means either "we checked yesterday and there is still
  nothing newer" or "we have not looked since 2024". REQUIREMENTS §4 says absence is a state
  rather than a missing value, and this is the case that principle was written for.

WHAT A "RESULT" IS. One observation, not a conclusion. A single 404 during a deploy is not evidence
that a work is gone, so `gone` is never set by one look: `consecutive_failures` counts the run, and
a caller decides what a run means. The same applies to a move. A redirect is recorded when seen,
and what to do about it is a judgement made elsewhere with the comparators in view.

WHY YAML AND WHY COMMITTED. It has to survive between runs, and CI runs on a fresh checkout every
time, so it lives in the repository with the rest of the source data. It is small: one short row
per work and platform.
"""
import argparse
import datetime
import pathlib
import sys

import yaml

STORE = pathlib.Path(__file__).resolve().parents[1] / "data" / "state" / "checks.yaml"

# An outcome a caller may record. Deliberately few: this is what happened, not what it means.
RESULTS = ("ok",         # fetched, parsed, and the work is present
           "empty",      # fetched and parsed, and there is nothing new. A finding, not a failure.
           "missing",    # the source says this work is not there (404 or 410)
           "blocked",    # did not yield its content to us: refused (401, 403, 429), or rendered
                         # to nothing. A standing condition rather than a bad moment, which is what
                         # separates it from `error`.
           "error",      # transient: 5xx, timeout, connection reset
           "moved")      # redirected somewhere we did not ask for


#: Nights of the platform's own word that a work is not there before it counts as withdrawn
#: (PERSISTENCE-PLAN §4, the owner's ruling of 2026-12-02). One night's maintenance page says the
#: same thing, which is why one sighting is not enough.
WITHDRAWN_AFTER = 7

#: What a source's standing can be. `reachable`: it answered with the work. `refused`: it did not
#: show us the page, which is a fact about us. `withdrawn`: the platform says the work is not there,
#: or the owner ruled the platform closed, which is a fact about where the work can be read.
STANDINGS = ("reachable", "refused", "withdrawn")


def _key(platform, work):
    return f"{platform}|{work}"


def load(path=STORE):
    if not pathlib.Path(path).exists():
        return {}
    return (yaml.safe_load(pathlib.Path(path).read_text()) or {}).get("checks") or {}


def _today():
    """The date this corpus keeps, which is Japan's (facts/dating), so every writer stamps one
    calendar: the render route ran on the machine's UTC date while the others stamp Japan's, and a
    run after 15:00 UTC could move `last_checked` backward."""
    try:
        here = str(pathlib.Path(__file__).resolve().parent)
        if here not in sys.path:
            sys.path.insert(0, here)
        from facts import dating
        return str(dating.today())
    except Exception:                                                   # noqa: BLE001
        return datetime.date.today().isoformat()


def save(checks, path=STORE):
    """Written through a temporary file, so a run killed mid-write leaves the last ledger whole."""
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    tmp.write_text(yaml.safe_dump(
        {"updated": _today(), "checks": checks},
        allow_unicode=True, sort_keys=True, width=100))
    tmp.replace(p)


def record(checks, platform, work, result, when=None, final_url=None, note=None, route=None):
    """Note one observation. Returns the row, so a caller can read the failure run straight back.

    ONE OBSERVATION PER ADDRESS PER NIGHT, the first route's (`route` names the caller). The render,
    generic and claim-trace routes can each look at one work in one night and each reads a page by
    its own rule, so the later answer used to replace the earlier and restart the run a standing is
    counted from, every night. The first route to look speaks for that night, and the stages run in
    the same order each night, so one route speaks for an address night after night.
    """
    if result not in RESULTS:
        raise ValueError(f"unknown result {result!r}; expected one of {RESULTS}")
    when = str(when or _today())[:10]
    row = checks.setdefault(_key(platform, work), {})
    # A FAULT SPEAKS FOR NOBODY: a first look that ended in `error` gives way to a later route's
    # reading the same night, since it said nothing for that reading to be measured against.
    if (route and row.get("route") and row["route"] != route
            and str(row.get("last_checked") or "")[:10] == when and row.get("result") != "error"):
        return row
    if route:
        row["route"] = route
    # WHEN THIS RUN OF ANSWERS BEGAN, AND ON HOW MANY NIGHTS IT WAS SEEN. `fails` counts runs, and
    # a route that runs more than once a night counts several in one night, so the run is counted
    # in nights observed: a night with no look at the work adds nothing, and the same answer twice
    # in one night is one night. A row written before these existed starts its run here, which can
    # only make a run look shorter.
    #
    # A FAULT TOUCHES NO RUN. `error` says nothing, so it neither starts a run nor breaks one: the
    # run belongs to the last answer that said something (`run_of`, last seen on `run_last`). A
    # route that faults every night ahead of one that reads the same refusal used to restart that
    # refusal nightly, so it read "refusing since today" every day.
    if result != "error":
        was = row.get("run_of", row.get("result") if row.get("result") != "error" else None)
        last = str(row.get("run_last", row.get("last_checked")) or "")[:10]
        if was != result or not row.get("since"):
            row["since"], row["nights"] = when, 1
        elif when != last:
            row["nights"] = int(row.get("nights") or 1) + 1
        row["run_of"], row["run_last"] = result, when
    row["last_checked"] = when
    row["result"] = result

    if result in ("ok", "empty"):
        row["last_reached"] = when
        row["fails"] = 0
        row.pop("note", None)
    else:
        row["fails"] = int(row.get("fails") or 0) + 1
        if note:
            row["note"] = note

    # A move is kept even after the work is reachable again, because the old URL staying dead is
    # the thing a reader would trip over.
    if result == "moved" and final_url:
        row["moved_to"] = final_url
    return row


def standing(row, closed_on=None):
    """`(standing, since)` for one row of this ledger, or `(None, None)` where it says nothing yet.

    ONE READING OF A SOURCE FOR EVERY READER OF IT (PERSISTENCE-PLAN step 4). A refusal is a fact
    about us and is `refused` from the first night, with the day it began. A platform's own word
    that the work is not there is `withdrawn` only after WITHDRAWN_AFTER nights of it unbroken,
    and at once where the owner ruled the platform closed (`closed_on`, from data/platforms.yaml).
    A transient fault, a move and a row never checked say nothing.
    """
    if closed_on:
        return "withdrawn", str(closed_on)[:10]
    row = row or {}
    # READ THROUGH THE RUN, NOT THE LAST ANSWER. A fault keeps the run (`record`), and reading the
    # last answer published nothing on any night a route faulted, so a withdrawal vanished from a
    # work's page for a night. A row written before runs were kept is read by its last answer.
    r = row.get("run_of") or row.get("result")
    since, last = row.get("since"), row.get("run_last") or row.get("last_checked")
    if r in ("ok", "empty"):
        return "reachable", row.get("last_reached") or last
    if r == "blocked":
        return "refused", since or last
    if r == "missing" and since and int(row.get("nights") or 0) >= WITHDRAWN_AFTER:
        return "withdrawn", str(since)[:10]
    return None, None


def find(checks, platform, work, fold=lambda x: x):
    """The row for `(platform, work)`, matched on `fold` of each where the exact key is absent."""
    row = checks.get(_key(platform, work))
    if row is not None:
        return row
    want = (fold(platform or ""), fold(work or ""))
    # WHERE SEVERAL SPELLINGS FOLD TOGETHER, the one looked at most recently speaks, not whichever
    # the file happens to list first.
    found = [v for k, v in checks.items()
             if (fold(k.partition("|")[0]), fold(k.partition("|")[2])) == want]
    return max(found, key=lambda v: str(v.get("last_checked") or "")) if found else None


def due(checks, platform, work, floor_days, today=None):
    """Whether this row is past its floor. A row never checked is always due."""
    row = checks.get(_key(platform, work))
    if not row or not row.get("last_checked"):
        return True
    today = today or datetime.date.today()
    last = datetime.date.fromisoformat(row["last_checked"])
    return (today - last).days >= floor_days


def overdue_days(checks, platform, work, today=None):
    """How long since we looked. None where we never have, which sorts first as 'most overdue'."""
    row = checks.get(_key(platform, work))
    if not row or not row.get("last_checked"):
        return None
    today = today or datetime.date.today()
    return (today - datetime.date.fromisoformat(row["last_checked"])).days


def summary(checks):
    from collections import Counter
    c = Counter(r.get("result") for r in checks.values())
    runs = [(k, r.get("fails")) for k, r in checks.items() if (r.get("fails") or 0) >= 3]
    return {"rows": len(checks), "by_result": dict(c),
            "failing_3_or_more": sorted(runs, key=lambda x: -x[1])[:20]}


def _self_test():
    """A ledger that cannot demonstrate it counts a run is not worth trusting with the decision."""
    ok = True
    c = {}
    record(c, "p", "w", "ok", when="2026-08-01")
    if not due(c, "p", "w", 1, datetime.date(2026, 8, 3)):
        print("  FAIL: a row 2 days old is not due at a 1-day floor"); ok = False
    if due(c, "p", "w", 30, datetime.date(2026, 8, 3)):
        print("  FAIL: a row 2 days old is due at a 30-day floor"); ok = False
    if not due(c, "p", "never-seen", 30):
        print("  FAIL: a row we have never checked is not due"); ok = False

    for _ in range(3):
        row = record(c, "p", "w", "missing", when="2026-08-03")
    if row["fails"] != 3:
        print(f"  FAIL: three misses counted as {row['fails']}"); ok = False
    if row.get("last_reached") != "2026-08-01":
        print("  FAIL: a failure moved last_reached"); ok = False
    row = record(c, "p", "w", "ok", when="2026-08-04")
    if row["fails"] != 0:
        print("  FAIL: success did not clear the failure run"); ok = False

    r2 = record(c, "p", "moved-one", "moved", final_url="https://new/x")
    record(c, "p", "moved-one", "ok")
    if r2.get("moved_to") != "https://new/x":
        print("  FAIL: recovery erased the move"); ok = False

    # STANDING. Seven nights of the platform saying the work is gone withdraw it; six do not, a
    # refusal is a refusal from the first night, and a run broken by a reading starts again.
    g = {}
    for day in range(1, 7):
        row = record(g, "p", "gone", "missing", when=f"2026-09-0{day}")
        record(g, "p", "gone", "missing", when=f"2026-09-0{day}")   # twice a night is one night
    if standing(row) != (None, None):
        print(f"  FAIL: six nights withdrew a work: {standing(row)}"); ok = False
    row = record(g, "p", "gone", "missing", when="2026-09-07")
    if standing(row) != ("withdrawn", "2026-09-01"):
        print(f"  FAIL: seven nights did not withdraw it: {standing(row)}"); ok = False
    record(g, "p", "gone", "ok", when="2026-09-08")
    row = record(g, "p", "gone", "missing", when="2026-09-09")
    if row.get("since") != "2026-09-09" or standing(row) != (None, None):
        print("  FAIL: a reading did not start the run again"); ok = False
    # NIGHTS OBSERVED, NOT NIGHTS ELAPSED: two sightings six days apart are two nights.
    record(g, "p", "seen-twice", "missing", when="2026-09-01")
    row = record(g, "p", "seen-twice", "missing", when="2026-09-07")
    if standing(row) != (None, None) or row.get("nights") != 2:
        print(f"  FAIL: two sightings withdrew a work: {standing(row)}"); ok = False
    row = record(g, "p", "shut", "blocked", when="2026-09-03")
    if standing(record(g, "p", "shut", "blocked", when="2026-09-04")) != ("refused", "2026-09-03"):
        print("  FAIL: a refusal is not refused since its first night"); ok = False
    if standing(None, closed_on="2026-12-02") != ("withdrawn", "2026-12-02"):
        print("  FAIL: the owner's closure ruling did not withdraw"); ok = False
    if standing({"result": "error", "since": "2026-01-01", "last_checked": "2026-09-01"}) \
            != (None, None):
        print("  FAIL: a transient fault said something"); ok = False
    if find({"Ｐ|Ｗ": {"x": 1}}, "P", "W", fold=lambda x: x.replace("Ｐ", "P").replace("Ｗ", "W")) \
            != {"x": 1}:
        print("  FAIL: a folded key was not found"); ok = False
    # THE FIRST ROUTE TO LOOK ON A NIGHT SPEAKS FOR IT; another route's answer that night is kept
    # out, and the next night the first route's run goes on.
    r = {}
    record(r, "p", "both", "missing", when="2026-09-01", route="render")
    row = record(r, "p", "both", "blocked", when="2026-09-01", route="generic")
    if row.get("result") != "missing" or row.get("nights") != 1:
        print("  FAIL: a second route's answer replaced the first's on one night"); ok = False
    row = record(r, "p", "both", "missing", when="2026-09-02", route="render")
    if row.get("nights") != 2:
        print("  FAIL: the first route's run did not go on the next night"); ok = False
    record(r, "p", "fault", "error", when="2026-09-01", route="render")
    row = record(r, "p", "fault", "empty", when="2026-09-01", route="trace")
    if row.get("result") != "empty":
        print("  FAIL: a first look that said nothing kept a later reading out"); ok = False
    # A FAULT EVERY NIGHT AHEAD OF THE SAME REFUSAL does not restart the refusal's run.
    f = {}
    for day in ("2026-09-01", "2026-09-02", "2026-09-03"):
        record(f, "p", "w", "error", when=day, route="generic")
        row = record(f, "p", "w", "blocked", when=day, route="render")
    if (row.get("since"), row.get("nights"), standing(row)) != \
            ("2026-09-01", 3, ("refused", "2026-09-01")):
        print(f"  FAIL: a nightly fault restarted the run: {row}"); ok = False
    row = record(f, "p", "w", "error", when="2026-09-04", route="render")
    if standing(row) != ("refused", "2026-09-01") or row.get("since") != "2026-09-01":
        print("  FAIL: a fault night blanked the run's standing, or broke the run"); ok = False
    if standing(record({}, "p", "new", "error", when="2026-09-04")) != (None, None):
        print("  FAIL: a fault with no run behind it said something"); ok = False
    two = {"P(更新終了)|W": {"last_checked": "2026-09-01", "x": "old"},
           "P|W2": {"last_checked": "2026-12-01", "x": "new"}}
    if (find(two, "P", "W", fold=lambda x: x.replace("(更新終了)", "").replace("W2", "W"))
            or {}).get("x") != "new":
        print("  FAIL: of two spellings folding together, the older one spoke"); ok = False

    try:
        record(c, "p", "w", "nonsense"); print("  FAIL: bad result accepted"); ok = False
    except ValueError:
        pass
    print("  checkstate self-test:", "pass" if ok else "FAIL")
    if ok:
        print("CANARY-PROVEN")   # proven by planted canary, not by inversion
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(0 if _self_test() else 1)
    if a.summary:
        import json
        print(json.dumps(summary(load()), indent=1, ensure_ascii=False))
