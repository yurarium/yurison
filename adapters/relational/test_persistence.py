#!/usr/bin/env python3
"""persistence: no work leaves the corpus without a ruling.

COVERS = ['adapters/relational/persistence.py']
"""
import pathlib
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import persistence as p                                                 # noqa: E402
import testkit                                                          # noqa: E402


def store(works, forwards=(), ruled=()):
    """A store holding only what the comparison reads."""
    db = sqlite3.connect(":memory:")
    db.executescript("CREATE TABLE work (id TEXT PRIMARY KEY, title TEXT);"
                     "CREATE TABLE superseded (id TEXT PRIMARY KEY, work TEXT, credit TEXT,"
                     " publisher TEXT);"
                     "CREATE TABLE scope_ruling (work TEXT PRIMARY KEY, disposition TEXT);")
    db.executemany("INSERT INTO work VALUES (?, ?)", works)
    db.executemany("INSERT INTO superseded (id, work) VALUES (?, ?)", forwards)
    db.executemany("INSERT INTO scope_ruling VALUES (?, ?)", ruled)
    db.commit()                     # an open write makes `backup` wait on it for good
    return db


def main(s):
    prev = store([("w00001", "残る"), ("w00002", "合わさる"), ("w03443", "きっと、彼女が好きだから"),
                  ("w00004", "外れる"), ("w00005", "見直す")],
                 forwards=[("w00009", "w00001")])
    # w03443 AS IT WAS: minted again under another id, and not marked as the same work.
    new = store([("w00001", "残る"), ("w00003", "合わさった先"), ("w03529", "きっと、彼女が好きだから")],
                forwards=[("w00002", "w00003"), ("w00009", "w00001")],
                ruled=[("w00004", "out-of-scope"), ("w00005", "review")])
    s.eq(p.lost(prev, new), [("w00005", "見直す"), ("w03443", "きっと、彼女が好きだから")],
         "a work minted again under another id is lost, and so is one only under review; a merge, "
         "a scope ruling and a work still held are not")
    s.eq(p.lost(store([("w00001", "a")], forwards=[("w00009", "w00001")]), store([("w00002", "b")])),
         [("w00001", "a"), ("w00009", "a")],
         "an id the last store forwarded was published, and has to keep resolving")
    s.check(p.resolves("w1", {"w3": ""}, {"w1": "w2", "w2": "w3"}, set()),
            "a chain of retired ids is followed to the work it reaches")
    s.check(not p.resolves("w1", {}, {"w1": "w2", "w2": "w1"}, set()),
            "and a loop reaches nothing")

    with tempfile.TemporaryDirectory() as d:
        s.raises(FileNotFoundError, lambda: p.check(pathlib.Path(d) / "absent.sqlite",
                                                    pathlib.Path(d) / "absent.sqlite"),
                 "a comparison with no baseline has not passed")
        a, b = pathlib.Path(d) / "prev.sqlite", pathlib.Path(d) / "new.sqlite"
        for path, db in ((a, prev), (b, new)):
            out = sqlite3.connect(path)
            db.backup(out)
            out.close()
        s.eq(len(p.check(a, b)), 2, "and the files are read as the rows were")
        s.eq(p.main(["--check", "--prev", str(a), "--store", str(b)]), 1,
             "the command fails where a work is lost")
        s.eq(p.main(["--check", "--prev", str(b), "--store", str(b)]), 0, "and passes where none is")
        s.eq(p.main(["--check", "--prev", str(pathlib.Path(d) / "absent.sqlite"), "--store", str(b)]),
             1, "and fails, saying why, where there is nothing to compare with")

    # THE BASELINE IS THE STORE THIS TREE'S HISTORY PUBLISHED, not simply the newest one.
    import json
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, text=True,
                                      check=True).stdout.strip()
        g("init", "-q")
        g("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q",
          "--allow-empty", "-m", "a")
        first = g("rev-parse", "HEAD")
        g("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q",
          "--allow-empty", "-m", "b")
        g("checkout", "-q", "-b", "side", first)
        g("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q",
          "--allow-empty", "-m", "c")
        later = g("rev-parse", "master") if g("branch", "--list", "master") else g("rev-parse", "main")
        real_root, real_gh, real_slug = p.ROOT, p._gh, p.repo_slug
        p.ROOT, p.repo_slug = pathlib.Path(d), (lambda: "o/r")
        tags = {"store-new": (later, "2026-12-02T04:00:00Z"), "store-old": (first, "2026-12-01T04:00:00Z")}
        def gh(*args, timeout=None):
            if args[:2] == ("release", "list"):
                return json.dumps([{"tagName": k, "createdAt": v[1]} for k, v in tags.items()])
            return tags[args[1].rsplit("/", 1)[1]][0] + "\n"
        p._gh = gh
        try:
            s.check(p.is_ancestor(first) and not p.is_ancestor(later),
                    "a commit in the tree's history is its ancestor, and one only on another line is not")
            s.eq(p.baseline_tag(), "store-old",
                 "a tree that never held the newest store's works is compared with the store it descends from")
            s.check(not p.is_ancestor("0" * 40),
                    "a commit the clone does not hold, as a runner's clone does not hold a later "
                    "publish, is not in its history")
            tags["store-unseen"] = ("1" * 40, "2026-12-03T04:00:00Z")
            s.eq(p.baseline_tag(), "store-old",
                 "so a newer store from a commit the clone never fetched is passed over, not an error")
        finally:
            p.ROOT, p._gh, p.repo_slug = real_root, real_gh, real_slug


if __name__ == "__main__":
    sys.exit(testkit.run(main, __file__))
