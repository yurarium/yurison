#!/usr/bin/env python3
"""captureguard.py: a capture that does not parse or has collapsed is set back.

COVERS = ['adapters/captureguard.py']
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import captureguard as cg
import testkit


def capture(works, chapters):
    return yaml.safe_dump({"works": [{"title": f"作品{i}", "chapters": [{"title": f"第{n}話"}
                                      for n in range(chapters)]} for i in range(works)]},
                          allow_unicode=True)


def main(s):
    f, P = cg.fault, "data/source/x.yaml"
    was = capture(30, 10).encode()
    s.eq(f(P, was, capture(30, 9).encode()), None, "a capture a little smaller stands")
    s.check("300 chapters to 60" in f(P, was, capture(30, 2).encode()),
            "one holding a fraction of its chapters does not, though every work is there")
    s.check("30 rows to 10" in f(P, was, capture(10, 10).encode()), "nor one holding a third of its works")
    s.eq(f(P, was, capture(15, 10).encode()), None, "half is allowed, and under half is not")
    s.eq(f(P, capture(9, 1).encode(), capture(1, 1).encode()), None,
         "a capture too small to judge by share is left")
    s.check("does not parse" in f(P, was, was[:len(was) - 7] + "  - [".encode()),
            "a file cut short is refused")
    s.check("does not parse" in f("data/queue/q.json", b"{}", b'{"a": '), "and so is a JSON one")
    s.check("does not parse" in f(P, was, "作品".encode()[:-1]), "and one cut inside a character")
    s.eq(f(P, was, None), "the file was deleted", "and a file that is gone")
    s.check(f(P, was, b"") is not None, "and one emptied")
    s.eq(f("data/queue/q.yaml", was, capture(1, 1).encode()), None, "a queue drains, and may")
    s.check(f("data/queue/q.yaml", was, b"a: [") is not None, "but has to parse")
    s.eq(f(P, was, capture(30, 2).encode() + b"# " + b"x" * len(was)), None,
         "a file that has not shrunk is not read against its old self, which is what keeps this quick")
    s.eq(f(P, None, capture(1, 1).encode()), None, "a new capture has nothing to have fallen from")
    s.check(f(P, None, b"a: [") is not None, "and has to parse")

    s.eq(cg.commands("data/source/m/C1.yaml", ["m-title", "m-isbn"],
                     [{"paths": ["data/source/m/*"], "producer": "stage-print:m-*"}]), ["m-isbn"],
         "where nothing says which of several, one is named, so one trouble is one issue")
    s.eq(cg.commands("data/source/m/C1.yaml", ["m-title", "m-isbn"],
                     [{"paths": ["data/source/m/*"], "producer": "stage-print:m-*"}], every=True),
         ["m-isbn", "m-title"], "and all of them where all have lost what they wrote")
    entries = [{"paths": ["data/source/g/*-feeds.yaml"], "producer": "stage-a:feeds*"},
               {"paths": ["data/source/y.yaml"], "producer": "stage-a:yomonga"}]
    known = ["feeds", "feeds-comic-days", "feeds-days", "yomonga"]
    s.eq([cg.commands(p, known, entries) for p in
          ("data/source/y.yaml", "data/source/g/comic-days-feeds.yaml",
           "data/source/g/ichicomi-feeds.yaml", "data/source/other.yaml")],
         [["yomonga"], ["feeds-comic-days"], ["feeds"], ["capture:data/source/other.yaml"]],
         "the command that wrote a file is named, by the platform in its name where several could")

    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],   # noqa: E731
                                        cwd=d, check=True, capture_output=True)
        (d / "data" / "source").mkdir(parents=True)
        (d / "adapters").mkdir()
        for n in ("good", "bad", "gone"):
            (d / "data" / "source" / f"{n}.yaml").write_bytes(was)
        git("init", "-q")
        git("add", ".")
        git("commit", "-qm", "x")
        new = capture(31, 10)
        (d / "data/source/good.yaml").write_text(new)
        (d / "data/source/bad.yaml").write_text(new[:-3] + "\n  - [")
        (d / "data/source/gone.yaml").unlink()
        (d / "data/source/作.yaml").write_text("a: [")
        r = subprocess.run([sys.executable, cg.__file__, "--root", str(d), "--report", str(d / "r.json")],
                           capture_output=True, text=True)
        s.eq(r.returncode, 0, f"setting a capture back does not stop the run {r.stderr[-300:]}")
        s.eq([(d / f"data/source/{n}.yaml").read_bytes() for n in ("good", "bad", "gone")],
             [new.encode(), was, was], "the good capture stands and the others are the committed ones")
        s.check(not (d / "data/source/作.yaml").exists(), "a new file that does not parse is removed")
        s.eq({(o["ok"], o["stage"]) for o in json.loads((d / "r.json").read_text())},
             {(False, "captures")}, "and each is a failure in the report")

    # THE REAL REGISTRY NAMES A REAL COMMAND, or a failure is filed under an id nothing clears.
    import producers
    real = cg.known_commands(cg.pathlib.Path(__file__).resolve().parents[1])
    # A COMMAND WITH A CADENCE HAS TO BE FOUND FROM ITS FILE, or what it wrote is put back while its
    # success stands, and nothing asks it again for a week or a month.
    root = pathlib.Path(__file__).resolve().parents[1]
    timed = {c["id"] for f in (root / "adapters").glob("stage-*.yaml")
             for c in yaml.safe_load(f.read_text(encoding="utf-8"))["commands"] if c.get("every_days")}
    named = {c for e in producers.load() for p in e.get("paths") or [] if e.get("status") == "run"
             for c in cg.commands(p, real, producers.load(), every=True)}
    s.eq(sorted(timed - named - {"cited-pages"}), [],
         "every command with a cadence is named by the registry; cited-pages writes no capture")
    for path, want in (("data/source/webpages/yomonga.yaml", ["yomonga"]),
                       ("data/source/gigaviewer/comic-days-series-feeds.yaml",
                        ["gigaviewer-series-feeds-comic-days"]),
                       ("data/source/gigaviewer/ichicomi-series-feeds.yaml", ["gigaviewer-series-feeds"])):
        s.eq(cg.commands(path, real, producers.load()), want, f"{path} is its own command's")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "captureguard"))
