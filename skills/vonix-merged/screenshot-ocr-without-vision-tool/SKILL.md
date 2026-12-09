---
name: screenshot-ocr-without-vision-tool
description: Use when no vision tool - OCR screenshots locally.
author: hermes
version: 1.0.0
category: productivity
tags:
  - ocr
  - screenshots
  - tesseract
  - vision-fallback
---

<!-- provenance: hermes-oro:productivity/screenshot-ocr-without-vision-tool sha256:8b05024e0efbd113; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Screenshot OCR without a vision tool

Subagents frequently lack `vision_analyze` even though the parent has it. Transcribe with local tesseract instead of giving up or guessing.

## When to Use

- A task asks you to read/transcribe text from images but `vision_analyze` is not in your tool
  list — this happens to subagents *and* to parent sessions whose profile has no vision toolset,
  so probe for the capability rather than assuming the parent has it.
- The only handle on an image is a local file path (a cached user attachment, a saved
  screenshot) and no image-capable model route is available.
- Game/launcher/error-dialog screenshots where a single wrong character (a Java class name, a
  version string) invalidates the answer.
- Any case where you must prove a screenshot contains *no* text in a region, not merely fail to
  read it.

## 0. Probe for an existing binary first

`which tesseract` before anything else. A packaged or previously-installed tesseract turns a
multi-step extract into one command, and most small clean UI screenshots need nothing more:

```bash
python3 -c "from PIL import Image; im=Image.open('in.png'); im.convert('RGB').resize((im.width*4,im.height*4), Image.LANCZOS).save('up.png')"
tesseract up.png - --psm 6
```

A 4x LANCZOS upscale with `--psm 6` reads a light-on-dark UI panel correctly on the first try;
skip the invert/threshold ladder until a config actually fails. Only fall through to the
no-install download path in §1 when the probe comes back empty.


## 1. Get tesseract without touching the system

Do NOT `pacman -S`/`apt install` if you can avoid it. Download-only, then extract:

```bash
sudo pacman -Sw --noconfirm tesseract tesseract-data-eng tesseract-data-osd   # downloads to /var/cache/pacman/pkg
P=$SCRATCH/tess; mkdir -p $P
for f in leptonica-* tesseract-[0-9]* tesseract-data-eng-* tesseract-data-osd-*; do
  bsdtar -xf /var/cache/pacman/pkg/$f.pkg.tar.zst -C $P
done
export LD_LIBRARY_PATH=$P/usr/lib TESSDATA_PREFIX=$P/usr/share/tessdata
$P/usr/bin/tesseract --version   # 5.x + leptonica => works
```

Pitfalls:
- `--cachedir` pointing at a user-owned scratch dir fails with "Permission denied" even under sudo (root-squash style). Download to the default system cache, then extract as the normal user.
- `python3 -m ensurepip --user` fails inside Hermes venvs; don't chase pip, the tesseract binary is the path of least resistance.

## 2. Preprocess for game/UI screenshots

- Composite RGBA onto **black** for light-on-dark UI, then invert to dark-on-light for tesseract; also try the non-inverted copy — sometimes only one works.
- Upscale 3x-8x with LANCZOS + `ImageOps.autocontrast`; try thresholds 110/150/190.
- Run several configs and keep the consensus: `--psm 7` and `--psm 8` for single lines, `--psm 6` for blocks, `--psm 11` (sparse) to prove a region has *no* text.

## 3. Locate text by pixel projection, not by guessing crops

Count bright pixels per row (`g>200`), group consecutive rows into bands, print each band's x-extent. That finds every text line and its exact bbox in one pass. Then crop each band with padding and OCR it alone. Whole-image OCR on a busy background returns garbage everywhere, which is easy to misread as "no text".

## 4. Verify, don't trust a single OCR string

- **Character-width arithmetic**: exception classes, IDs, and version strings have known lengths. Measure word runs (column runs of empty pixels = spaces, gaps >= 6px) and compare `width / avg_char_advance` against the expected character count. A match within 1-2% confirms no dropped or extra words.
- **ASCII pixel art fallback**: print the crop as `#`/`+`/`.` at one char per source pixel (threshold ~150-170; a 5-7px Minecraft pixel font becomes human-readable). Use it to settle ambiguous glyphs and to tell real text from background streaks.
- Canonical strings: `Internal Exception: io.netty.handler.codec.EncoderException: java.lang.NullPointerException`. Snap near-miss OCR (`joneiiy`, `Gncoderreeplion`, `javalana`) to the real identifier only when the geometry check also agrees.

## 5. Report

Give screen kind + verbatim lines + per-line pixel bbox, and mark anything clipped by a widget as clipped rather than inventing the tail.
