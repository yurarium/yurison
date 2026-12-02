#!/usr/bin/env python3
"""No work leaves the corpus without a ruling (REQUIREMENTS §4, PERSISTENCE-PLAN step 1).

WHY THIS EXISTS. §4 says a work leaves only by a takedown a person writes, and `build.py` was meant
to hold that by refusing to shrink. Its guard compares with `data/build/works.json`, which the build
writes only when asked, so on an ordinary run it never compared anything. And it compared counts:
a work lost on a day another arrived left the count where it was. きっと、彼女が好きだから shipped
as w03443 and was minted again as w03529, and w03443's page led nowhere for four weeks without
anything noticing.

THIS COMPARES IDENTIFIERS. Every work the last published store holds, and every identifier it
forwards, must still resolve in the new one: to a work it holds, through `superseded` to one it
holds, or to a scope ruling that took the work out. Anything else is a loss.

    relational/persistence.py --fetch                 the latest published store, into the baseline path
    relational/persistence.py --check [--prev P] [--store S]
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import relational                                                       # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
#: WHERE THE LAST PUBLISHED STORE IS KEPT for a check run by hand. Under data/cache, which git
#: ignores, because it is a copy of a release and not part of the tree.
BASELINE = ROOT / "data" / "cache" / "published-store.sqlite"
STORE = ROOT / "data" / "relational.db"
#: A SCOPE RULING THAT TAKES A WORK OUT. `review` keeps it, so a work under review that vanished
#: would still be a loss.
OUT = ("out-of-scope",)


def _open(path):
    """Through the store's one opener, which `adapters/lint/onewriter` asks every reader to use."""
    return relational.open_db(path)


def held(db):
    """What a store says about its identifiers: `(works, forwards, ruled_out)`.

    `works` maps each id to its title, `forwards` maps a retired id to the one it became, and
    `ruled_out` is the set a scope ruling took out of the corpus.
    """
    works = dict(db.execute("SELECT id, title FROM work"))
    forwards = {i: w for i, w in db.execute("SELECT id, work FROM superseded WHERE work IS NOT NULL")}
    ruled = {w for (w,) in db.execute(
        f"SELECT work FROM scope_ruling WHERE disposition IN ({','.join('?' * len(OUT))})", OUT)}
    return works, forwards, ruled


def resolves(wid, works, forwards, ruled):
    """Whether `wid` reaches a work the store holds, or a ruling that took it out.

    A CHAIN IS FOLLOWED, because a retired id can name another retired id, and a loop is not an
    answer: w01234 forwarded to w01220, which was itself retired, and readers following that
    address landed nowhere.
    """
    seen = set()
    while wid not in seen:
        if wid in works or wid in ruled:
            return True
        seen.add(wid)
        if wid not in forwards:
            return False
        wid = forwards[wid]
    return False


def lost(prev, new):
    """`[(id, title)]` for each identifier the previous store answered for and the new one does not.

    THE PREVIOUS STORE'S FORWARDS COUNT TOO. An id it already forwarded was published once, as
    a page that sends a reader on, and has to keep doing so.
    """
    p_works, p_forwards, _ = held(prev)
    n = held(new)
    asked = dict(p_works)
    for old, became in p_forwards.items():
        asked.setdefault(old, p_works.get(became, ""))
    return sorted((i, t) for i, t in asked.items() if not resolves(i, *n))


def repo_slug():
    """`owner/name` of this repository, for asking GitHub for its releases: the runner's own
    `GITHUB_REPOSITORY` where there is one, else the origin remote."""
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"],
                         capture_output=True, text=True, check=True).stdout.strip()
    tail = url.split(":")[-1] if "://" not in url else url.split("/", 3)[-1]
    return tail.removesuffix(".git").strip("/")


#: HOW LONG A CALL TO GITHUB MAY TAKE, in seconds. A stalled download in the update run would
#: otherwise wait for the job's own limit and cost the night's commit and publish with it.
ASK_S, DOWNLOAD_S = 60, 300


def _gh(*args, timeout=ASK_S):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True,
                          timeout=timeout).stdout


def is_ancestor(sha, head="HEAD"):
    """Whether commit `sha` is in `head`'s history. Raises where git cannot say.

    A COMMIT THE CLONE DOES NOT HOLD IS NOT IN ITS HISTORY. A runner fetches the pushed ref alone,
    so a store published after a branch was cut names a commit the clone has never seen, and git
    answers that with an error rather than a no. Asked first, so the search goes on to the store
    the branch does descend from.
    """
    held = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{sha}^{{commit}}"],
                          capture_output=True, text=True, timeout=ASK_S)
    if held.returncode != 0:
        return False
    r = subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", sha, head],
                       capture_output=True, text=True, timeout=ASK_S)
    if r.returncode in (0, 1):
        return r.returncode == 0
    raise RuntimeError(f"git cannot say whether {sha[:12]} is in {head}'s history: "
                       f"{r.stderr.strip() or r.returncode}")


def baseline_tag(head="HEAD", limit=30):
    """The newest published store made from a commit in `head`'s history.

    NOT SIMPLY THE NEWEST. A tree older than the last nightly publish, a branch cut before it or
    a re-run of an old commit, never held the works that publish minted, and judged against it
    every one reads as lost. The store its own history published is the one it must answer for.
    """
    repo = repo_slug()
    tags = json.loads(_gh("release", "list", "--repo", repo, "--limit", str(limit),
                          "--json", "tagName,createdAt"))
    for t in sorted(tags, key=lambda t: t["createdAt"], reverse=True):
        sha = _gh("api", f"repos/{repo}/commits/{t['tagName']}", "--jq", ".sha").strip()
        if is_ancestor(sha, head):
            return t["tagName"]
    raise RuntimeError(f"none of the last {limit} published stores was made from a commit this "
                       "clone holds in its history; a shallow clone may need more depth")


def fetch(to=BASELINE, head="HEAD"):
    """Download the store this tree's history last published to `to`. Raises where it cannot."""
    tag = baseline_tag(head)
    with tempfile.TemporaryDirectory() as d:
        _gh("release", "download", tag, "--repo", repo_slug(), "--pattern", "corpus.sqlite",
            "-D", d, timeout=DOWNLOAD_S)
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(pathlib.Path(d, "corpus.sqlite")), str(to))
    return tag


def check(prev_path=BASELINE, store_path=STORE):
    """`[(id, title)]` lost between the two stores. Raises FileNotFoundError where either is
    missing: a comparison that could not be made has not passed (REVIEW-RUBRIC R3)."""
    for p in (prev_path, store_path):
        if not pathlib.Path(p).exists():
            raise FileNotFoundError(f"{p} is not there; `adapters/relational/persistence.py --fetch` gets the "
                                    "last published store")
    with _open(prev_path) as prev, _open(store_path) as new:
        return lost(prev, new)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--prev", default=str(BASELINE))
    ap.add_argument("--store", default=str(STORE))
    ap.add_argument("--json", action="store_true", help="print the losses as JSON")
    a = ap.parse_args(argv)
    if a.fetch:
        print(f"fetched {fetch(pathlib.Path(a.prev))} into {a.prev}")
    if a.check:
        try:
            gone = check(a.prev, a.store)
        except FileNotFoundError as e:
            print(f"no comparison was made: {e}", file=sys.stderr)
            return 1
        if a.json:
            print(json.dumps([{"id": i, "title": t} for i, t in gone], ensure_ascii=False))
        for i, t in gone:
            print(f"lost: {i} {t}", file=sys.stderr)
        print(f"{len(gone)} work(s) the last published store answered for are not answered for now",
              file=sys.stderr)
        return 1 if gone else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
