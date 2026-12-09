# App icon and favicon for a built UI

A built app with no `<link rel="icon">` and no `/favicon.ico` route shows the
browser's generic default. Browsers request `/favicon.ico` on their own, so the
asset has to exist as a route even when the page never references it.

## Procedure

1. **Confirm what is actually missing.** Grep the page templates for
   `rel="icon"` / `apple-touch-icon`, then probe the routes:
   `for p in /icon.svg /favicon.ico /icon-192.png /apple-touch-icon.png; do curl -s -o /dev/null -w "$p %{http_code}\n" $srv$p; done`
   A 404 on every one means the tab is showing a default, not a branding bug.
2. **Do not crop a detailed emblem into an icon.** An illustration or logo with
   texture fills its whole canvas and dissolves into noise at 16px. Test before
   committing: downscale to 16x16 and print the pixel map.
   ```python
   tiny = im.resize((16,16), Image.LANCZOS).convert("L")
   for y in range(16):
       print("".join("@#+. "[min(4, (255-tiny.getpixel((x,y)))//52)] for x in range(16)))
   ```
   If the mark is unreadable, draw a purpose-made glyph: one bold shape on a
   branded field, thick enough to survive the downscale. Identity comes from the
   colour and the silhouette, not from detail.
3. **Ship the full set** — `icon.svg` (crisp at any size, browsers prefer it),
   `favicon.ico` with 16/32/48 embedded, `icon-192.png`, `icon-512.png`,
   `apple-touch-icon.png` (180). Route all of them and link them in the `<head>`
   of every page, not just the landing page.

## SVG-to-PNG conversion traps

- **Verify the renderer honoured gradients and alpha.** A generic image
  converter may silently fall back to a lossy internal SVG renderer that drops
  `<linearGradient>` and transparency, producing a flat or greyscale image. Check
  the output rather than trusting the exit code:
  `Image.open(p).mode` (want `RGBA`), a corner pixel (want alpha 0 if the icon is
  rounded), and a mid-mark pixel (want the brand colour, not grey).
- **Render through a browser when the converter is wrong.** Headless Chrome
  screenshotting the SVG at the exact pixel size, on a transparent background,
  is a reliable fallback and needs no extra toolchain:
  set `Emulation.setDefaultBackgroundColorOverride` to `{r:0,g:0,b:0,a:0}`, size
  the viewport to the target, navigate to the file, `Page.captureScreenshot`.
- **Escape `--` out of SVG comments.** Some SVG parsers treat a double hyphen
  inside `<!-- -->` as invalid XML and abort the whole conversion; mention
  palette variable names like `--violet` in prose instead.
- **A 16x16 favicon is a different design from a 512px icon.** Scale the SVG
  down and inspect, rather than assuming a legible full-size mark stays legible.
