#!/bin/bash
# Route-pinned OMP merge dispatch for one cluster (parameterized route).
# Usage: run_merge.sh <CLUSTER> <OUT.md> <provider/model> <expected_provider> <expected_model> [thinking]
set -o pipefail
SCRATCH=/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src
CLUSTER="$1"
OUT="$2"
MODEL="${3:-g0i/deepseek-v4.1-flash}"
EXP_PROVIDER="${4:-g0i}"
EXP_MODELID="${5:-deepseek-v4.1-flash}"
THINKING="${6:-high}"

# 1) Route identity gate (JSON metadata must name exact provider+model)
PROBE=$(omp -p --no-session --no-pty --no-rules --no-context-files --no-tools --mode json \
  --model "$MODEL" --thinking "$THINKING" \
  'Reply exactly ROUTE_OK and include no other text.' 2>&1)
TAG=$(printf '%s' "$MODEL" | tr '/' '_')
printf '%s\n' "$PROBE" > "$SCRATCH/route-probe-$TAG-$CLUSTER.json"
PROVIDER=$(printf '%s' "$PROBE" | grep -o '"provider":"[^"]*"' | head -1 | cut -d'"' -f4)
MODELID=$(printf '%s' "$PROBE" | grep -o '"model":"[^"]*"' | head -1 | cut -d'"' -f4)
MARKER=$(printf '%s' "$PROBE" | grep -c ROUTE_OK)
printf 'route-probe: provider=%s model=%s marker=%s\n' "$PROVIDER" "$MODELID" "$MARKER"
if [ "$PROVIDER" != "$EXP_PROVIDER" ] || [ "$MODELID" != "$EXP_MODELID" ] || [ "$MARKER" -lt 1 ]; then
  echo "ROUTE_MISMATCH: got $PROVIDER/$MODELID, expected $EXP_PROVIDER/$EXP_MODELID"; exit 64
fi

# 2) Merge run (packet via @file; bounded by caller's timeout)
omp -p --no-session --no-pty --no-rules --no-context-files \
  --model "$MODEL" --thinking "$THINKING" \
  "@$SCRATCH/packet-$CLUSTER.md" > "$OUT" 2> "$OUT.err"
RC=$?
printf 'MERGE_EXIT=%s OUT_BYTES=%s\n' "$RC" "$(stat -c%s "$OUT" 2>/dev/null || echo 0)"
exit $RC
