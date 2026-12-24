#!/usr/bin/env python3
"""run_stage.py and the Stage A manifest that drives it."""
import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit
import run_stage

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main(s):
    a_hanging_command_is_one_failure(s)
    asked_again(s)
    # Substitution is what lets CI and a person run the same command with different roots.
    got = run_stage.expand(["a", "{CACHE}/giga", "--retrieved", "{R}"],
                           {"CACHE": "/c", "R": "2026-08-03"})
    s.eq(got, ["a", "/c/giga", "--retrieved", "2026-08-03"], "placeholders expand")
    s.eq(run_stage.expand(["plain"], {"R": "x"}), ["plain"], "text without a placeholder is left")

    spec = yaml.safe_load((ROOT / "adapters" / "stage-a.yaml").read_text())
    s.check(len(spec["commands"]) >= 10, "the manifest carries the stage")
    # EVERY STAGE MANIFEST, not only Stage A's: the rules below are what keep a failure named.
    cmds = [c for f in sorted((ROOT / "adapters").glob("stage-*.yaml"))
            for c in yaml.safe_load(f.read_text())["commands"]]

    ids = [c["id"] for c in cmds]
    s.eq(len(ids), len(set(ids)), "command ids are unique, so a failure names one command")

    for c in cmds:
        script = ROOT / c["argv"][0]
        s.check(script.exists(), f"{c['id']} points at a script that exists: {c['argv'][0]}")
        # Every adapter must be tolerated or the stage stops at the first flaky publisher. This is
        # the deliberate meaning of the old shell `|| true`, made explicit.
        s.check("optional" in c, f"{c['id']} states whether its failure may cost the run")

    # A cache placeholder is needed by anything that caches, or CI and local runs diverge silently.
    for c in cmds:
        if "--cache" in c["argv"]:
            i = c["argv"].index("--cache")
            s.check("{CACHE}" in c["argv"][i + 1], f"{c['id']} takes its cache root from the caller")


def outcomes(s):
    """A failing optional command is recorded and does not fail the stage; a required one does."""
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "ok.py").write_text("print('fine')\n")
        (d / "bad.py").write_text("import sys; print('the host said no'); sys.exit(2)\n")
        def run(required_bad):
            (d / "m.yaml").write_text(yaml.safe_dump({"sequential": True, "commands": [
                {"id": "fine", "optional": True, "argv": [str(d / "ok.py")]},
                {"id": "down", "optional": not required_bad, "argv": [str(d / "bad.py")]}]}))
            rep = d / "report.json"
            rep.unlink(missing_ok=True)
            rc = subprocess.run([sys.executable, str(ROOT / "adapters" / "run_stage.py"),
                                 str(d / "m.yaml"), "--retrieved", "2026-10-15", "--cache", str(d),
                                 "--report", str(rep)], capture_output=True, text=True).returncode
            return rc, json.loads(rep.read_text())
        rc, rep = run(False)
        s.eq(rc, 0, "an optional source failing is an outcome, so the stage succeeds")
        down = next(o for o in rep if o["id"] == "down")
        s.eq((down["ok"], down["error"], down["stage"]), (False, "the host said no", "m"),
             "and the report says which source failed, why, and in which stage")
        rc, _ = run(True)
        s.eq(rc, 1, "a required command failing fails the stage")

        # WHAT A COMMAND WARNS OF REACHES THE RUN'S PAGE, which reads a warning only where a line begins.
        (d / "warns.py").write_text("print('read 5'); print('::warning title=t::the notice changed')\n")
        (d / "m.yaml").write_text(yaml.safe_dump({"commands": [
            {"id": "warns", "optional": True, "argv": [str(d / "warns.py")]}]}))
        out = subprocess.run([sys.executable, str(ROOT / "adapters" / "run_stage.py"), str(d / "m.yaml"),
                              "--retrieved", "2026-10-15", "--cache", str(d)], capture_output=True, text=True).stdout
        s.eq([l for l in out.splitlines() if "read 5" in l or "notice" in l],
             ["       | read 5", "::warning title=t::the notice changed"],
             "a command's warning stands at the start of its line, and the rest under its name")

        # A WEEKLY COMMAND RUNS WHEN ITS LAST SUCCESS IS A WEEK OLD, OR HAS NEVER HAPPENED.
        led = d / "ledger.yaml"
        led.write_text(yaml.safe_dump({"sources": {"recent": {"last_ok": "2026-10-13"},
                                                   "stale": {"last_ok": "2026-10-01"}}}))
        cmds = [{"id": x, "every_days": 7} for x in ("recent", "stale", "never")] + [{"id": "each"}]
        s.eq([c["id"] for c in run_stage.due(cmds, "2026-10-15", str(led))],
             ["stale", "never", "each"], "a weekly command waits until it is due")


def a_hanging_command_is_one_failure(s):
    """A command that runs past its limit is stopped and recorded as failed, not left to hang."""
    cmd = {"id": "sleeper", "argv": ["-c", "import time; time.sleep(5)"], "timeout_minutes": 0.01}
    cid, rc, _secs, _out, err = run_stage.run_one(cmd, {})
    s.eq((cid, rc), ("sleeper", 124), "a command past its limit is stopped with a failure code")
    s.check("did not finish" in err, "and the reason says so")


def asked_again(s):
    """A network fault is worth one more try, and the stage's own time limit is kept."""
    import json
    import subprocess
    import tempfile
    t = run_stage.transient
    s.check(t(1, "Traceback…\nhttp.client.IncompleteRead: IncompleteRead(3 bytes read)"),
            "a body cut short is a network fault")
    s.check(t(1, "urllib.error.HTTPError: HTTP Error 503: Service Unavailable"), "and so is a busy host")
    s.check(not t(1, "KeyError: 'title'"), "a page of another shape is not")
    s.check(not t(1, "HTTP Error 404: Not Found"), "nor a page that is not there")
    s.check(not t(1, "3 of 40 timed out\nHEALTH: resolved 3 works. Refusing to write."),
            "nor an adapter that refused to write")
    s.check(not t(124, "stopped after 40 minute(s); connection reset"), "nor one that had its time")
    s.check(not t(0, "1 page timed out"), "nor one that worked")
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "flaky.py").write_text(
            "import pathlib,sys\np=pathlib.Path(sys.argv[1]); n=p.exists(); p.touch()\n"
            "sys.exit(0 if n else 'ConnectionResetError: connection reset by peer')\n")
        (d / "down.py").write_text("import sys; sys.exit('URLError: timed out')\n")
        (d / "slow.py").write_text("import time; time.sleep(30)\n")
        def go(cmds, *extra, after=0.1):
            (d / "m.yaml").write_text(yaml.safe_dump({"sequential": True, "commands": [
                dict(c, optional=True) for c in cmds]}))
            (d / "r.json").unlink(missing_ok=True)
            code = ("import sys; sys.path.insert(0, %r); import run_stage; run_stage.AGAIN_AFTER = %r; "
                    "sys.exit(run_stage.main())" % (str(ROOT / "adapters"), after))
            subprocess.run([sys.executable, "-c", code, str(d / "m.yaml"), "--retrieved", "2026-12-24",
                            "--cache", str(d), "--report", str(d / "r.json"), *extra],
                           capture_output=True, text=True)
            return [(o["id"], o["ok"], o["error"]) for o in json.loads((d / "r.json").read_text())]
        s.eq(go([{"id": "flaky", "argv": [str(d / "flaky.py"), str(d / "seen")]},
                 {"id": "down", "argv": [str(d / "down.py")]}]),
             [("flaky", True, ""), ("down", False, "URLError: timed out")],
             "what a network fault stopped is asked once more, and reported once")
        import time
        t = time.time()
        s.eq(go([{"id": "down", "argv": [str(d / "down.py")]}], "--minutes", "0.5", after=20),
             [("down", False, "URLError: timed out")], "with no time for another try, the first is the answer")
        s.check(time.time() - t < 10, "and it is not waited for")
        got = go([{"id": "slow", "argv": [str(d / "slow.py")]},
                  {"id": "after", "argv": [str(d / "slow.py")]}], "--minutes", "0.03")
        s.eq([(i, ok) for i, ok, _ in got], [("slow", False), ("after", False)],
             "a stage out of time records what was stopped and what never started")
        s.check("did not finish" in got[0][2] and "run out" in got[1][2], "and says which")


if __name__ == "__main__":
    sys.exit(testkit.run(lambda s: (main(s), outcomes(s)), "run_stage"))
