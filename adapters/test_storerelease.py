#!/usr/bin/env python3
"""storerelease.py: a release is published when its asset is whole, and tried again until it is.

COVERS = ['adapters/storerelease.py']
"""
import contextlib
import io
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import storerelease
import testkit


class Hub:
    """A releases API that fails in the ways given, one per call to the named verb."""

    def __init__(self, size, **faults):
        self.size, self.faults, self.there, self.calls = size, faults, None, []

    def __call__(self, _release, verb, tag, *rest):
        self.calls.append(verb)
        fault = (self.faults.get(verb) or [None]).pop(0) if self.faults.get(verb) else None
        if verb == "view":
            if fault:
                raise OSError(fault)
            if self.there is None:
                raise OSError("release not found")
            return json.dumps(self.there)
        if verb == "create":
            self.there = {"isDraft": False, "assets": [{"name": "c.sqlite", "size": self.size}]}
            if fault == "no asset":
                self.there["assets"] = []
            if fault == "cut short":
                self.there["assets"][0]["size"] -= 1
            if fault == "nothing":
                self.there = None
            if fault == "draft":
                self.there["isDraft"] = True
            if fault:
                raise OSError("connection reset by peer")
        if verb == "edit":
            self.there["isDraft"] = False
        if verb == "upload":
            self.there["assets"] = [{"name": "c.sqlite", "size": self.size}]
        return ""


def main(s):
    with tempfile.TemporaryDirectory() as d:
        asset = pathlib.Path(d, "c.sqlite")
        asset.write_bytes(b"x" * 10)

        def go(**faults):
            hub, slept = Hub(10, **faults), []
            with contextlib.redirect_stderr(io.StringIO()):
                try:
                    got = storerelease.publish(asset, "t", gh=hub, sleep=slept.append)
                except OSError as e:
                    got = str(e)
            return got, hub.calls.count("create"), hub.calls.count("upload"), len(slept)
        s.eq(go(), ("t", 1, 0, 0), "a release that works is made once")
        s.eq(go(create=["nothing"]), ("t", 2, 0, 1), "one that was never made is made again")
        s.eq(go(create=["no asset"]), ("t", 1, 1, 1), "one made without its asset is given it")
        s.eq(go(create=["cut short"]), ("t", 1, 1, 1), "and one whose asset is short is given it whole")
        s.eq(go(create=["draft"]), ("t", 1, 1, 1),
             "one left a draft, which no consumer can see, is published")
        s.eq(go(view=["HTTP 502"]), ("t", 1, 0, 1),
             "a view that failed is not taken for a release that is not there")
        s.eq(go(create=["nothing"] * 9), ("connection reset by peer", 5, 0, 4),
             "and a failure that lasts is raised")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "storerelease"))
