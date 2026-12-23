#!/usr/bin/env python3
"""childproc.py: a time limit that stops the whole of what a command started.

COVERS = ['adapters/childproc.py']
"""
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import childproc
import testkit


def main(s):
    s.eq(childproc.run([sys.executable, "-c", "import sys; print('a'); print('b', file=sys.stderr); sys.exit(3)"]),
         (3, "a\n", "b\n"), "a command's status and both its streams come back")
    rc, out, err = childproc.run([sys.executable, "-c", "import sys; print('a', flush=True); print('b', file=sys.stderr)"],
                                 merge=True)
    s.eq((rc, out, err), (0, "a\nb\n", ""), "merged, both are in the output in order")
    # THE CHILD OF THE CHILD, which is Chromium under a browser adapter. It writes after the limit
    # if it is left running, and it holds the output pipe open.
    with tempfile.TemporaryDirectory() as d:
        mark = pathlib.Path(d, "wrote")
        inner = f"import time,pathlib; time.sleep(3); pathlib.Path({str(mark)!r}).touch()"
        outer = ("import subprocess,sys,time; print('started', flush=True); "
                 f"subprocess.Popen([sys.executable, '-c', {inner!r}]); time.sleep(30)")
        t = time.time()
        rc, out, _ = childproc.run([sys.executable, "-c", outer], limit=1)
        s.eq((rc, out), (124, "started\n"), "a command past its limit answers 124 with what it said")
        s.check(time.time() - t < 10, "and promptly")
        time.sleep(3)
        s.check(not mark.exists(), "and what it had started is stopped with it")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "childproc"))
