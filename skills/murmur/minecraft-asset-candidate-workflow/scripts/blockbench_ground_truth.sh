#!/bin/bash
# blockbench_ground_truth.sh - real-editor acceptance screenshots for model candidates.
# usage: bb_ground_truth.sh <model.bbmodel> [more models...]
#
# For each bbmodel: make a scaled copy in bb_run/ (scale = 16/max_span when span > 60) so the
# default camera frames the whole creature, launch real Blockbench under Xvfb with SwiftShader
# WebGL flags, and capture two root screenshots. Output: bb_run/gt_<tag>.png and gt_<tag>_2.png.
#
# Requires: Xvfb, ImageMagick `import`, and Blockbench extracted as AppRun (set BB_APP to the
# squashfs-root/AppRun path or the AppImage itself). Tag derives from the model filename.
set -u
WORK="${BB_GT_DIR:-$PWD}"
RUN="$WORK/bb_run"
mkdir -p "$RUN"

find_app() {
  if [ -n "${BB_APP:-}" ] && [ -x "$BB_APP" ]; then echo "$BB_APP"; return 0; fi
  for c in "$WORK/squashfs-root/AppRun" "$(dirname "${BASH_SOURCE[0]}")/../../../squashfs-root/AppRun"; do
    [ -x "$c" ] && { echo "$c"; return 0; }
  done
  find "$HOME/.hermes/profiles" -maxdepth 8 -name AppRun -path '*squashfs-root*' 2>/dev/null | head -1
}
APP="$(find_app)"; [ -n "$APP" ] && [ -x "$APP" ] || { echo "NO_BLOCKBENCH_APPRUN (set BB_APP)"; exit 1; }
command -v import >/dev/null || { echo "NO_IMAGEMAGICK_IMPORT"; exit 1; }
command -v Xvfb >/dev/null || { echo "NO_XVFB"; exit 1; }

# ---- scaled copies (geometry proportions only; uv rects untouched, so textures stay mapped)
for src in "$@"; do
  [ -f "$src" ] || { echo "missing $src"; continue; }
  base="$(basename "$src")"; tag="${base%.*}"
  python3 - "$src" "$RUN/${tag}_scaled.bbmodel" <<'PY'
import json, sys
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src))
els = d.get('elements', [])
if not els:
    print('no elements:', src); sys.exit(1)
xs = []; ys = []; zs = []
for c in els:
    if 'from' in c and 'to' in c:
        for k, arr in enumerate((xs, ys, zs)):
            arr.append(c['from'][k]); arr.append(c['to'][k])
span = max(max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)) or 1
s = min(1.0, 16.0/span)
lo = [min(xs), min(ys), min(zs)]
for c in els:
    if 'from' in c and 'to' in c:
        c['from'] = [round((c['from'][i]-lo[i])*s, 4) for i in range(3)]
        c['to']   = [round((c['to'][i]-lo[i])*s, 4) for i in range(3)]
json.dump(d, open(dst, 'w'))
print(f'{src}: span={span} scale={s:.3f}')
PY
done

# ---- virtual display + real editor
pkill -f 'Xvfb :99' 2>/dev/null; sleep 1
Xvfb :99 -screen 0 1500x1050x24 >/tmp/bb_gt_xvfb.log 2>&1 &
for i in $(seq 1 10); do sleep 1; DISPLAY=:99 xdpyinfo >/dev/null 2>&1 && break; done
DISPLAY=:99 xdpyinfo >/dev/null 2>&1 || { echo "XVFB_FAILED"; exit 1; }

FLAGS="--no-sandbox --disable-dev-shm-usage --disable-gpu --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader"
for src in "$@"; do
  base="$(basename "$src")"; tag="${base%.*}"
  shot="$RUN/${tag}_scaled.bbmodel"
  [ -f "$shot" ] || shot="$src"
  pkill -f squashfs-root/AppRun 2>/dev/null; sleep 2
  DISPLAY=:99 "$APP" $FLAGS "$shot" >/tmp/bb_gt_electron.log 2>&1 &
  sleep 12
  DISPLAY=:99 import -window root "$RUN/gt_${tag}.png" 2>/dev/null
  sleep 10
  DISPLAY=:99 import -window root "$RUN/gt_${tag}_2.png" 2>/dev/null
  echo "captured $tag (read bb_run/gt_${tag}*.png with vision before judging)"
done

pkill -f squashfs-root/AppRun 2>/dev/null
pkill -f 'Xvfb :99' 2>/dev/null
echo GT_DONE
ls -la "$RUN" | tail -n +2
