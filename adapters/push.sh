#!/usr/bin/env bash
# Push this branch's commits onto whatever has landed on it since. The branch checked out, whichever
# it is: a run dispatched on another branch must not put that branch on `main`.
#
# TWO DIFFERENT FAILURES. A push refused because somebody pushed first needs a rebase; one that
# could not reach the host needs a wait. The loop this replaces answered both with an immediate
# `git pull --rebase`, which on a dead connection failed too and ended the run with the day's
# captures unpushed.
#
# ONTO WHATEVER LANDED MEANWHILE. A person pushing code during a run made the push a
# non-fast-forward on 2026-10-15, and the store was never published. The run's commit holds only
# data, so it rebases cleanly onto a code commit. Where a person also regenerated a file this run
# writes, the run's hunk wins (`-X theirs` is the commit being replayed): it is the later reading of
# the same source. `--autostash`, because what a gate rewrote is left in the tree uncommitted.
#
# RETRY_WAITS replaces the waits, for the test.
set -u
branch=$(git rev-parse --abbrev-ref HEAD)
for wait in 0 ${RETRY_WAITS:-10 30 90 180}; do
  sleep "$wait"
  git push origin "HEAD:$branch" && exit 0
  git fetch origin "$branch" || continue
  git rebase --autostash -X theirs FETCH_HEAD || {
    git rebase --abort
    echo "::error::what this run committed conflicts with what was pushed meanwhile"
    exit 1
  }
done
echo "::error::the push did not reach the remote"
exit 1
