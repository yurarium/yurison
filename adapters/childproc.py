#!/usr/bin/env python3
"""Run a child command with a limit that stops everything it started.

WHY NOT `subprocess.run(timeout=…)`. It kills the one process it started. A browser adapter starts
Chromium, which starts a dozen more, and those outlive the adapter: they hold memory and go on
writing while the compile reads. The child gets a process group of its own here, and the limit
stops the group.
"""
import os
import signal
import subprocess

#: Seconds between asking a group to stop and making it.
GRACE = 5


def _stop(proc):
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        try:
            proc.wait(GRACE)
        except subprocess.TimeoutExpired:
            continue
        if sig == signal.SIGTERM:
            # THE LEADER HAS GONE AND ITS CHILDREN MAY NOT HAVE, so the group is still made to stop.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        return


def run(argv, limit=None, cwd=None, merge=False):
    """`(returncode, stdout, stderr)`; 124 where `limit` seconds passed. `merge` puts both streams
    in stdout, in the order they were written."""
    proc = subprocess.Popen(argv, cwd=cwd, start_new_session=True, text=True, errors="replace",
                            stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT if merge else subprocess.PIPE)
    try:
        out, err = proc.communicate(timeout=limit)
        return proc.returncode, out or "", err or ""
    except subprocess.TimeoutExpired:
        _stop(proc)
        try:
            out, err = proc.communicate(timeout=GRACE)
        except subprocess.TimeoutExpired as e:
            out, err = (x.decode("utf-8", "replace") if isinstance(x, bytes) else x
                        for x in (e.stdout, e.stderr))
        return 124, out or "", err or ""
    except BaseException:
        _stop(proc)
        raise
