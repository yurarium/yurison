#!/usr/bin/env python3
"""runhealth.py: a source's failures are counted across runs and become one issue, then none.

COVERS = ['adapters/runhealth.py']
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit                                                          # noqa: E402
import runhealth as rh                                                  # noqa: E402


def main(s):
    a_failure_stands_over_a_success(s)
    an_issue_about_the_run(s)
    a_missing_report_is_a_failure(s)
    down = {"id": "comicboost", "ok": False, "error": "HTTP 503", "stage": "stage-a"}
    up = {"id": "comicboost", "ok": True, "stage": "stage-a"}
    other = {"id": "kadokomi", "ok": True, "stage": "stage-a"}

    led = rh.record({}, [down, other], "2026-10-15", "run/1")
    e = led["sources"]["comicboost"]
    s.eq((e["consecutive"], e["failing_since"], e["error"]), (1, "2026-10-15", "HTTP 503"),
         "a failure starts a count and remembers why and since when")
    s.eq(led["sources"]["kadokomi"]["last_ok"], "2026-10-15", "and a success is dated")

    for d in ("2026-10-15b", "2026-10-16"):
        led = rh.record(led, [down], d)
    e = led["sources"]["comicboost"]
    s.eq((e["consecutive"], e["failing_since"]), (3, "2026-10-15"),
         "three runs down in a row, still dated from the first")
    s.eq(led["sources"]["kadokomi"]["last_ok"], "2026-10-15",
         "and a source not run this time is left as it was")

    acts = rh.plan(led, {})
    s.eq([(a["action"], a["title"]) for a in acts], [("open", "Source failing: comicboost")],
         "a source down three runs gets one issue")
    s.check("HTTP 503" in acts[0]["body"] and "2026-10-15" in acts[0]["body"],
            "which says why and since when")
    acts = rh.plan(led, {"Source failing: comicboost": 7})
    s.eq([(a["action"], a.get("number")) for a in acts], [("update", 7)],
         "and is updated, not duplicated, while it stays down")

    led = rh.record(led, [up], "2026-10-17")
    s.eq(led["sources"]["comicboost"]["consecutive"], 0, "a success resets the count")
    s.check("failing_since" not in led["sources"]["comicboost"], "and the run of failures ends")
    s.eq([(a["action"], a.get("number")) for a in rh.plan(led, {"Source failing: comicboost": 7})],
         [("close", 7)], "so its issue closes")

    mid = rh.record(rh.record({}, [down, other], "2026-10-15", "run/1"), [down], "2026-10-16")
    got = {r["source"]: r for r in rh.rows(mid)}
    s.eq((got["comicboost"]["consecutive"], got["comicboost"]["failing_since"],
          got["comicboost"]["error"]), (2, "2026-10-15", "HTTP 503"),
         "the store's row for a failing source carries its count, its start and its reason")
    s.eq((got["kadokomi"]["consecutive"], got["kadokomi"]["failing_since"], got["kadokomi"]["error"]),
         (0, None, None), "and a healthy one carries no failure to contradict its count")

    once = rh.record({}, [down], "2026-10-15")
    s.eq(rh.plan(once, {}), [], "one bad run is recorded and raises nothing")
    s.eq(rh._parse_outcome("fieldaudit=fail:2 findings"),
         {"id": "fieldaudit", "ok": False, "error": "2 findings", "stage": "checks"},
         "a check reports its outcome in one argument")


def a_missing_report_is_a_failure(s):
    """A stage that never wrote its report failed; it was read as "not run this time"."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        good = pathlib.Path(d) / "a.json"
        good.write_text('[{"id": "x", "ok": true}]')
        got = rh.read_reports([good, pathlib.Path(d) / "stage-b.json"])
        s.eq([(o["id"], o["ok"]) for o in got],
             [("x", True), ("report:a", True), ("report:stage-b", False)],
             "a report that is not there becomes a failed outcome")


def a_failure_stands_over_a_success(s):
    """A command that exits 0 and has its capture set back failed, on every run it does so."""
    led = {}
    both = [{"id": "x", "ok": True, "stage": "stage-a"}, {"id": "x", "ok": False, "error": "set back"}]
    for day in ("01", "02", "03"):
        led = rh.record(led, both, f"2026-12-{day}")
    e = led["sources"]["x"]
    s.eq((e["consecutive"], e.get("last_ok"), e["error"]), (3, None, "set back"),
         "the two outcomes of one run are one failure, so the count reaches an issue and a weekly "
         "command stays due")
    s.eq(rh.record({}, both[::-1], "2026-12-01")["sources"]["x"]["consecutive"], 1,
         "in whichever order they were reported")


def an_issue_about_the_run(s):
    p = rh.notice_plan
    s.eq(p("T", True, "why", {})["action"], "open", "trouble with no issue opens one")
    s.eq(p("T", True, "why", {"T": 4, "U": 5}),
         {"action": "update", "number": 4, "title": "T", "body": "why"}, "trouble that lasts updates it")
    s.eq((p("T", False, "", {"T": 4})["action"], p("T", False, "", {"U": 5})), ("close", None),
         "and it is closed when it stops, with nobody else's touched")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "runhealth"))
