# Playwright rendered visual gate

Use after the public HTTP gate for a static share page. Source/DOM checks are not visual acceptance.

## When

Desktop **and** a mobile width (390) for a new or layout-changed public HTML/SVG page.

## Recipe

Hermes venv Playwright + already-cached Chromium. Do not treat a missing Browser Use Chrome or an empty desktop app list as “no visual gate.”

```python
from playwright.sync_api import sync_playwright
from pathlib import Path

url = "https://share.vonix.network/<page>.html?v=<cachebust>"
out = Path("/tmp/share-ui")
out.mkdir(exist_ok=True)

def inspect(page, name, w, h):
    page.set_viewport_size({"width": w, "height": h})
    page.goto(url, wait_until="networkidle", timeout=30000)
    metrics = page.evaluate("""() => {
      const vw = window.innerWidth
      const issues = []
      for (const el of document.querySelectorAll('h1,h2,table,svg,.card,.nav,header')) {
        const r = el.getBoundingClientRect()
        if (r.right > vw + 1 || r.left < -1)
          issues.push({tag: el.tagName, right: Math.round(r.right), vw})
      }
      return {
        title: document.title,
        scrollW: document.documentElement.scrollWidth,
        overflow: issues,
        tables: document.querySelectorAll('table').length,
        svg: document.querySelectorAll('svg').length,
      }
    }""")
    page.screenshot(path=str(out / f"{name}.png"), full_page=True)
    return metrics
```

Viewports: `1440x1100` and `390x844`. **Pass when** `overflow == []` and `scrollW <= vw` at both widths, title/markers match, and a human or vision pass of the **full-page** shot finds no clip/overlap.

## Pitfalls

- A crop of the diagram that cuts the top boxes is a crop defect, not a live SVG defect. Re-screenshot the SVG node or the full page.
- `display:block` on `table` to “fix” overflow breaks table layout. Prefer `table-layout:fixed` + `overflow-wrap:anywhere` + `overflow-x:hidden` on `html,body`.
- Origin `200` is not the edge. Hit the public URL with a cache-bust query.
- Do not write “browser tools do not work” into skills. If one driver is absent, use this recipe.
