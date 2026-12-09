# App icon and favicon derivation

A missing or illegible favicon reads as an unfinished product, and the temptation
is to crop the existing brand emblem into one. That usually fails for a
measurable reason.

## Check whether an icon exists at all

A browser requests `/favicon.ico` on its own even when no `<link rel="icon">` is
present in the document. So the absence of a link tag does not mean the absence
of a favicon — and the presence of one does not mean any icon is being served.
Establish both:

```bash
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' https://<host>/favicon.ico
grep -rn 'rel="icon"\|apple-touch-icon' <web-root>/*.html
```

A detailed illustration sitting at some path is not an icon. Ask what the tab
will actually paint.

## Do not crop a detailed emblem into a 16px icon

An illustration that fills its canvas with content — a scene, a character, a
layered crest — has no dominant silhouette. Downscaled to 16px it becomes a grey
smudge, and no amount of resampling fixes it because the information density is
the problem, not the algorithm.

Test that before building on it: render the candidate at 16px and upscale it
nearest-neighbour to judge:

```python
from PIL import Image
im = Image.open('icon-512.png').convert('RGBA')
tiny = im.resize((16, 16), Image.LANCZOS)
tiny.resize((320, 320), Image.NEAREST).save('preview.png')
g = tiny.convert('L')
for y in range(16):
    print(''.join('@' if g.getpixel((x, y)) > 170 else
                  ('#' if g.getpixel((x, y)) > 110 else
                   ('+' if g.getpixel((x, y)) > 60 else '.'))
                  for x in range(16)))
```

A chevron, letterform or single glyph produces two clean diagonal strokes at that
size. A scene produces noise. If it is noise, build a purpose-made mark instead
of cropping.

## Design the mark for the size it lives at

- One shape, high contrast, generous negative space inside the safe area.
- Carry the brand's own accent colours (read the real tokens from the stylesheet)
  rather than inventing a palette for the icon.
- Use a rounded-square field so the icon holds up as a pinned tab and an app tile.
- Ship the set: `icon.svg` (crisp at every size), `favicon.ico` (multi-resolution
  16/32/48), `icon-192.png`, `icon-512.png`, `apple-touch-icon.png` (180), and link
  them explicitly. Keep the links on **every** page of the app, not just the root —
  a console or auth page reached directly gets the default icon otherwise.

## Rendering gradients out of an SVG

ImageMagick falls back to its internal MSVG renderer when no real SVG delegate is
installed, and that path silently drops `<linearGradient>`/`<filter>` — the output
is a greyscale, gradient-less image that still reports the right dimensions. Check
before trusting it:

```bash
convert -list delegate 2>/dev/null | grep -i 'svg =>'   # rsvg-convert present?
```

If the output is greyscale or the corners are the wrong colour, it did not render
the SVG you wrote. Headless Chrome renders it faithfully and is usually already
available; capture each size by navigating to the SVG at that viewport and
screenshotting with a transparent default background:

```python
c.call("Emulation.setDeviceMetricsOverride", width=px, height=px,
       deviceScaleFactor=1, mobile=False)
c.call("Emulation.setDefaultBackgroundColorOverride",
       color={"r": 0, "g": 0, "b": 0, "a": 0})
c.call("Page.navigate", url=f"file://{html_with_inline_svg}")
```

Then assert the result is actually colored before shipping it — sample the mark
and confirm more than one channel varies, and that the corner is transparent.
A byte-size check alone passes on a grey rectangle.

## Route the assets on the server

The favicon and its variants are separate routes, not part of the HTML:
`/icon.svg`, `/favicon.ico`, `/icon-192.png`, `/icon-512.png`,
`/apple-touch-icon.png`. Serve each with its correct `Content-Type`
(`image/svg+xml`, `image/x-icon`, `image/png`) — a wrong type gets MIME-blocked by
CSP and the icon silently does not load. Verify with `%{content_type}`, not just
`%{http_code}`.
