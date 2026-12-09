#!/bin/bash
# Phase 2 A/B: DeepSeek leg for 3 sample clusters, sequential (shared route).
set -o pipefail
SCRATCH=/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src
AB=$SCRATCH/ab-sample
mkdir -p "$AB"
MODEL='deploy/deepseek-ai/deepseek-v4.1-flash-1017'
printf 'A/B START=%s\n' "$(date -Is)"
for C in OC2 OC5 OC4; do
  printf '== %s ==\n' "$C"
  timeout 7200 "$SCRATCH/run_merge.sh" "$C" "$AB/$C-deepseek-out.md" "$MODEL" high
  RC=$?
  printf '%s exit=%s end=%s\n' "$C" "$RC" "$(date -Is)"
done
printf 'A/B END=%s\n' "$(date -Is)"
