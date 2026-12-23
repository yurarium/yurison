#!/usr/bin/env python3
"""Publish the compiled store as a release, and be sure it is there.

WHY A MODULE. Two workflows held the same `gh release create`, asked once. A dropped upload failed
the step after the run's ledger entry was already pushed, so `runslot.py` read the slot as covered
and nothing tried again until the next one, twelve hours on.

EACH TRY STARTS FROM WHAT IS THERE. A release may exist without its asset, or with one that did not
finish, so the asset's size is what says it was published.

    storerelease.py corpus.sqlite [--notes TEXT]      prints `tag=…`, and writes it to $GITHUB_OUTPUT
"""
import argparse
import datetime
import json
import os
import pathlib
import subprocess
import sys
import time

WAITS = (10, 30, 90, 180)
NOTES = ("The compiled corpus. Schema and format carry no guarantee; a consumer reads `store_stamp` "
         "and refuses what it does not know.")


def _gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise OSError(r.stderr.strip() or f"gh exited {r.returncode}")
    return r.stdout


def published(gh, tag, name, size):
    """True where the release holds the whole asset, None where there is no release at all."""
    try:
        got = json.loads(gh("release", "view", tag, "--json", "assets,isDraft"))
    except OSError as e:
        if "not found" in str(e).lower():
            return None
        raise
    return not got.get("isDraft") and any(
        x["name"] == name and x.get("size") == size for x in got.get("assets") or [])


def publish(asset, tag, notes=NOTES, gh=_gh, sleep=time.sleep):
    """Create the release and its asset, trying again after a failure. Raises where none worked."""
    asset = pathlib.Path(asset)
    size = asset.stat().st_size
    for wait in (*WAITS, None):
        try:
            there = published(gh, tag, asset.name, size)
            if there is None:
                gh("release", "create", tag, str(asset), "--title", tag, "--notes", notes)
            elif not there:
                gh("release", "upload", tag, str(asset), "--clobber")
                gh("release", "edit", tag, "--draft=false")
            if published(gh, tag, asset.name, size):
                return tag
            raise OSError(f"{tag} does not hold the whole of {asset.name}")
        except (OSError, subprocess.TimeoutExpired) as e:
            if wait is None:
                raise
            print(f"publishing {tag}: {e}; trying again in {wait}s", file=sys.stderr)
            sleep(wait)
    raise AssertionError("the last try returns or raises")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("asset")
    ap.add_argument("--notes", default=NOTES)
    a = ap.parse_args(argv)
    now = datetime.datetime.now(datetime.timezone.utc)
    tag = publish(a.asset, f"store-{now:%Y%m%d-%H%M}", a.notes)
    print(f"tag={tag}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"tag={tag}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
