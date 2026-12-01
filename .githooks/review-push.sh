#!/usr/bin/env bash
# The review step of pre-push (STANDING-INSTRUCTIONS §8a), shared by the pipeline and the site.
#
#   review-push.sh PIPE REMOTE < pre-push input
#
# PIPE is the pipeline's clone, whose remote main holds the published review.py. REMOTE is git's
# first argument to pre-push, the remote being pushed to. Every pushed commit that changes code must
# have a recorded review, however it was made: --no-verify, amend, cherry-pick, commit-tree.
#
# THE CHECK IS THE review.py PUBLISHED ON THE PIPELINE'S MAIN, asked of the remote with ls-remote.
# refs/remotes/origin/main is a local ref update-ref can move, and a missing ref once fell back to
# the working copy, which the change under review can edit. Not reachable means no push. The
# working copy is used only where the remote's main exists and holds no review.py yet.
set -uo pipefail
# THE PIPELINE'S OWN REPOSITORY: a hook run from a linked worktree exports GIT_DIR, which overrides
# `git -C "$PIPE"`, and the site's push then asked the site for review.py and fell back to the
# working copy. git names the variables itself; GIT_NO_REPLACE_OBJECTS is among them, so it is set
# after.
VARS="$(git rev-parse --local-env-vars)"
[ -n "$VARS" ] || { echo "pre-push: git named no repository variables to clear (§8a); not pushing" >&2; exit 1; }
unset $VARS
# OBJECTS AS PUSH SENDS THEM: with replace refs honoured, `git show "$MAIN:review.py"` could read a
# substitute for the published commit.
export GIT_NO_REPLACE_OBJECTS=1
PIPE="${1:?pipeline clone}"
REMOTE="${2:?remote}"
INPUT="$(cat)"

PRIVATE="$(mktemp -d)"
trap 'rm -rf "$PRIVATE"' EXIT
MAIN="$(git -C "$PIPE" ls-remote origin refs/heads/main 2>/dev/null | cut -f1)"
[ -n "$MAIN" ] || { echo "pre-push: could not ask the pipeline's remote for main (§8a); not pushing" >&2; exit 1; }
git -C "$PIPE" cat-file -e "$MAIN" 2>/dev/null || git -C "$PIPE" fetch -q origin main >/dev/null 2>&1
if git -C "$PIPE" cat-file -e "$MAIN:review.py" 2>/dev/null; then
  git -C "$PIPE" show "$MAIN:review.py" > "$PRIVATE/review.py"
elif git -C "$PIPE" cat-file -e "$MAIN" 2>/dev/null; then
  cp "$PIPE/review.py" "$PRIVATE/review.py" 2>/dev/null
fi
[ -s "$PRIVATE/review.py" ] || { echo "pre-push: no review.py to check this push with (§8a)" >&2; exit 1; }
# ISOLATED (-I): the script's own directory goes first on sys.path, and it is a private one.
printf '%s\n' "$INPUT" | python3 -I "$PRIVATE/review.py" prepush "$REMOTE"
