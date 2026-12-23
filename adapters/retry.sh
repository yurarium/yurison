#!/usr/bin/env bash
# Run a command, and again where it fails, after 10, 30, 90 and 180 seconds.
#
# FOR THE STEPS THAT TALK TO GITHUB. A connection reset cost the site a build on 2026-12-15 and a
# 502 failed a tick on 2026-12-04; each was over within the minute. About five minutes of trying
# outlasts that and still says when something is really wrong.
#
#     adapters/retry.sh gh workflow run site.yml --repo owner/name
#
# RETRY_WAITS replaces the waits, for the test.
set -u
for wait in ${RETRY_WAITS:-10 30 90 180} last; do
  "$@" && exit 0
  rc=$?
  [ "$wait" = last ] && break
  echo "failed ($rc): $1; trying again in ${wait}s" >&2
  sleep "$wait"
done
exit "$rc"
