#!/bin/bash
# Phase 3 bulk merge on the g0i carrier (deploy.com org paused 2026-12-09).
# Usage: run-bulk-g0i.sh <CLUSTER...>
set -o pipefail
SCRATCH=/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src
BULK=$SCRATCH/bulk-merge
mkdir -p "$BULK"
MODEL='g0i/deepseek-v4.1-flash'
printf 'BULK-G0I START=%s\n' "$(date -Is)"
for C in "$@"; do
  printf '== %s ==\n' "$C"
  python3 "$SCRATCH/build_packet.py" "$C"
  timeout 7200 "$SCRATCH/run_merge.sh" "$C" "$BULK/$C-deepseek-out.md" "$MODEL" g0i deepseek-v4.1-flash high
  RC=$?
  printf '%s exit=%s end=%s\n' "$C" "$RC" "$(date -Is)"
done
printf 'BULK-G0I END=%s\n' "$(date -Is)"
