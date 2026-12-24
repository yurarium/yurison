#!/usr/bin/env python3
"""salvage.py: one source that breaks the compile is set back and the rest is published.

COVERS = ['adapters/salvage.py']
"""
import contextlib
import io
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import salvage as sv
import testkit


def main(s):
    def admit(units, bad, tries=99):
        n = [0]

        def works(chosen):
            n[0] += 1
            return not set(chosen) & set(bad)
        good, out = sv.admit(units, works, lambda _n: n[0] < tries)
        return good, out, n[0]
    U = list("abcdefgh")
    s.eq(admit(U, "f")[:2], (list("abcdegh"), ["f"]), "the one that breaks the compile is found")
    s.eq(admit(U, "bg")[:2], (list("acdefh"), ["b", "g"]), "and two of them are")
    s.eq(admit(["a"], "a"), ([], ["a"], 0), "one alone needs no trial")
    s.check(admit([str(i) for i in range(64)], ["40"])[2] <= 7, "sixty-four take seven compiles")
    s.eq(admit(U, "abcdefgh")[:2], ([], U), "and where every one breaks it none is kept")
    good, bad, _ = admit(U, "f", tries=2)
    s.check("f" in bad and sorted(good + bad) == U and not set(good) & {"f"},
            "out of time, what was not tried is set back with it")

    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "data/source").mkdir(parents=True)
        (d / "data/names").mkdir()
        (d / "data/names/n").write_text("0")
        for n in "abc":
            (d / f"data/source/{n}.yaml").write_text("old")
        for c in (["init", "-q"], ["add", "."],
                  ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
            subprocess.run(["git", *c], cwd=d, check=True, capture_output=True)

        def today(**kw):
            for n in "abc":
                (d / f"data/source/{n}.yaml").write_text(kw.get(n, "new"))
            (d / "data/source/d.yaml").write_text(kw.get("d", "new"))
            (d / "data/names/n").write_text("0")

        def compile_(_seconds):
            # A compile leaves its mark, as the real one writes names: a trial must not read another's.
            n = d / "data/names/n"
            seen.append(n.read_text())
            n.write_text("written")
            texts = [f.read_text() for f in sorted((d / "data/source").glob("*.yaml"))]
            return "poison" not in texts and not broken, "\n".join(texts)

        def go():
            seen.clear()
            with contextlib.redirect_stdout(io.StringIO()):
                ok, bad, _ = sv.salvage(d, compile_, 25)
            return ok, bad, [f.read_text() for f in sorted((d / "data/source").glob("*.yaml"))]
        seen, broken = [], False
        today()
        s.eq((go(), len(seen)), ((True, {}, ["new"] * 4), 1), "a compile that works is run once")
        today(b="poison")
        s.eq(go(), (True, {"data/source/b.yaml": ["data/source/b.yaml"]}, ["new", "old", "new", "new"]),
             "the capture that breaks it is set back and the others are kept")
        s.eq(set(seen), {"0"}, "every trial starts from what stood before the first")
        s.eq((d / "data/names/n").read_text(), "written", "and what is left is the last compile's")
        today(d="poison")
        s.eq(go()[2], ["new", "new", "new"], "a new capture that breaks it is removed")
        # THE TIME IT HAS IS KEPT, counted in compiles that work, which are the long ones.
        t, plain = [0], compile_

        def slow(_seconds):
            ok, out = plain(_seconds)
            t[0] += 60 if ok else 1
            return ok, out
        today(b="poison")
        with contextlib.redirect_stdout(io.StringIO()):
            ok, bad, _ = sv.salvage(d, slow, 4, clock=lambda: t[0])
        s.check(ok and "data/source/b.yaml" in bad and t[0] <= 4 * 60,
                f"out of time it still ends with a compile that works, within its limit: {t[0]}s")

        # A COMPILE THAT HANGS is stopped soon enough to find what hangs it and keep the rest.
        t[0] = 0

        def hangs(seconds):
            ok, out = plain(seconds)
            t[0] += 60 if ok else seconds
            return ok, out
        today(b="poison")
        with contextlib.redirect_stdout(io.StringIO()):
            ok, bad, _ = sv.salvage(d, hangs, 30, clock=lambda: t[0])
        s.eq((ok, list(bad), t[0] <= 30 * 60), (True, ["data/source/b.yaml"], True),
             f"and the others are kept, inside the limit: {t[0]}s")

        # AT THE LENGTHS THE UPDATE RUN'S COMPILES TAKE, 59 to 117 seconds: how many sources go back
        # with the one that hangs, at worst, wherever it stands among them.
        def worst(n, minutes, takes):
            most = 0
            for culprit in range(n):
                now = [0]

                def trial(chosen):
                    hung = culprit in chosen
                    now[0] += takes * (sv.HANG if hung else 1)
                    return not hung
                now[0] = minutes * 60 / 4 + takes          # the first compile, and one without any
                _good, out = sv.admit(list(range(n)), trial,
                                      lambda k: now[0] + k * takes <= minutes * 60)
                now[0] += takes                             # and the one that is published
                s.check(culprit in out and now[0] <= minutes * 60, f"{n}, {takes}s: in time")
                most = max(most, len(out))
            return most
        s.eq([worst(30, 25, t) for t in (60, 98, 117)] + [worst(6, 14, t) for t in (60, 98)],
             [1, 1, 3, 1, 3], "few go back with it")

        # SET BACK TO AN EARLIER COPY, for captures written after the first compile, and not to the
        # commit: what the first compile read is kept.
        import guarded
        today(a="first")
        guarded.keep(["data/source"], d / "kept", d)
        (d / "data/source/b.yaml").write_text("poison")
        (d / "data/source/e.yaml").write_text("later")
        s.eq(sv.since(d, d / "kept")[0], ["data/source/b.yaml", "data/source/e.yaml"],
             "what was written since the copy is what is tried")
        seen.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            ok, bad, _ = sv.salvage(d, compile_, 25, changed=lambda r: sv.since(r, d / "kept"))
        s.eq((ok, list(bad), [f.read_text() for f in sorted((d / "data/source").glob("*.yaml"))]),
             (True, ["data/source/b.yaml"], ["first", "new", "new", "new", "later"]),
             "the one that breaks it goes back to the copy and the rest stand")
        (d / "data/source/e.yaml").unlink()

        # THE COMMAND ITSELF: what it exits with is what stops a run, and what it reports is what
        # opens an issue.
        import json
        (d / "c.py").write_text("import pathlib,sys\n"
                                "sys.exit(any('poison' in f.read_text() for f in pathlib.Path('data').rglob('*.yaml')))\n")

        def command(*extra):
            (d / "r.json").unlink(missing_ok=True)
            r = subprocess.run([sys.executable, str(pathlib.Path(sv.__file__).resolve()), "--report", "r.json",
                                *extra, "--", sys.executable, "c.py"], cwd=d, capture_output=True, text=True)
            return r.returncode, json.loads((d / "r.json").read_text()) if (d / "r.json").exists() else []
        today()
        s.eq(command(), (0, []), "a compile that works exits 0 and reports nothing")
        today(b="poison")
        rc, rep = command()
        s.eq((rc, [(o["id"], o["ok"]) for o in rep]), (0, [("capture:data/source/b.yaml", False)]),
             "one rescued exits 0 and the source it set back is reported as failed")
        (d / "data/names/x.yaml").write_text("poison")
        s.eq(command(), (1, []), "and where the tree itself does not compile the run is stopped")
        guarded.keep(["data/source"], d / "kept", d)
        (d / "data/source/a.yaml").write_text("weekly")
        rc, rep = command("--since", "kept")
        s.eq((rc, [(o["id"], o["ok"]) for o in rep]), (1, [("capture:data/source/a.yaml", False)]),
             "after a second compile, what the caller puts back is not left recorded as a success")
        (d / "data/names/x.yaml").unlink()

        broken = True
        today(b="poison")
        ok, bad, texts = go()
        s.eq((ok, bad, texts), (False, {}, ["new", "poison", "new", "new"]),
             "where the committed tree does not compile either, no source is blamed or set back")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "salvage"))
