# Blockbench headless verification (real-editor ground truth for model candidates)

Blockbench drives the FINAL acceptance: its viewport is backface-culled and maps UVs the way the
game-family editor does, so a homemade z-buffer/painter mirror cannot substitute for it — the mirror
paints faces double-sided (hiding real holes), and can manufacture defects reality lacks.

## Install

- Download `Blockbench_*.AppImage` from the GitHub releases of `JannisX11/blockbench` (curl the latest
  release asset), `chmod +x`, then run `--appimage-extract` ONCE to get `squashfs-root/AppRun`.
  Extraction happens in the CURRENT directory, so cd deliberately and anchor the AppRun path in scripts.

## Launch under a virtual display

```bash
Xvfb :99 -screen 0 1500x1050x24 &
export DISPLAY=:99
"$APP_RUN" --no-sandbox --disable-dev-shm-usage --disable-gpu --use-gl=angle \
  --use-angle=swiftshader --enable-unsafe-swiftshader /path/to/model.bbmodel &
```

- Passing the `.bbmodel` path as the argument opens the project with outliner, texture panel, and
  model loaded. Screenshot with ImageMagick: `import -window root out.png` (~11 s after launch, and
  one settled shot ~20 s later).
- **WebGL failure dialog** ("Error creating WebGL context. Try to update your graphics drivers.")
  means a GL flag set mismatch on a GPU-less virtual display, NOT that Blockbench is unusable. The
  flag set above (Angle + SwiftShader + `--enable-unsafe-swiftshader`) is the one that works; plain
  `--disable-gpu` without them still fails.
- Switch models by `pkill -f squashfs-root/AppRun` between launches; also `pkill -f "Xvfb :99"` at the
  end. A second launch reuses the same display.

## Camera-inside-large-models trap

- Blockbench opens models with span > ~60 units with the camera CLIPPED INSIDE a single cube face —
  the screenshot then shows only a flat grey surface while the outliner says the model loaded.
- Fix: open a SCALED COPY — scale every element's `from`/`to` by `(16 / max_span)` around the min
  corner. Leave the face `uv` rects untouched: Blockbench maps the same texture region (squeezed),
  proportions and voids stay faithful, and the default camera frames the whole creature. Pivots do
  not matter for static acceptance shots of axis-aligned models (they only drive skeletal animation).
- Always read the screenshot with a calibrated vision pass (dialog? outliner lists the bone names?
  model visible?) instead of trusting that the shot looks like a load — identical hashes across
  different models, or byte-equal blanks, mean the viewport state did not change.

## What this surface adjudicates

- Real see-through holes (double-sided mirror renderers mask them entirely; a backface-culled edit
  view shows the cage).
- Whether a reviewer's claimed "floating gap / detached part" exists in reality, or was a mirror or
  framing artifact (verify the claim in the editor view BEFORE geometry surgery).
- True material/UV mapping, scale relationship, and posture/silhouette reads.

If the acceptance shot cannot be produced, say "structural/local-only" plainly instead of calling the
model visually accepted.

## Atlas/UV audit companion rule

After building an atlas, count faces whose packed UV rect contains fully transparent texels. Zero
across all faces means the UV/pipeline is innocent — any reported holes then come from value collision
(dark-on-dark with the backdrop) or from real geometry gaps, both of which the editor screenshot will
show. Logs emitted by the editor process can arrive as null bytes: judge from the files on disk.
