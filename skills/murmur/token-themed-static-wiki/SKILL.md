---
name: token-themed-static-wiki
description: Use when building a fully themeable static wiki.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: creative
tags:
  - wiki
  - docs
  - static-site
  - design-tokens
  - theming
---

<!-- provenance: hermes-oro:creative/token-themed-static-wiki sha256:ec45325b9dd10683; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Token-themed static wiki

Use when a wiki/docs site must be re-skinnable by the owner without touching CSS, and must deploy as plain files behind nginx (no Node service, no framework).

**Scope boundary:** this skill is the *implementation mechanics* of a token-driven build. For information architecture, the article shell, navigation and search design, the admin surface, and the decision of whether to render statically or per request, use `modern-wiki-architecture` — it owns the *what* and *why*, and its `references/kb-corpus-conversion.md` owns bulk content conversion. Do not grow this file into a second architecture skill; keep it to build mechanics and the pitfalls specific to a token pipeline.

## Architecture that works

- `content/**.md` with YAML frontmatter is the only place prose lives.
- **Only that tree is public, and the walker must enforce it.** A build that walks
  `content/` publishes everything it finds there. Keep unreviewed material in a
  sibling staging directory *and* check that the walker's exclusion rule actually
  matches the name you chose — a skip rule written for dot-directories
  (`name.startsWith('.')`) does **not** exclude `_staging`, and the result is an
  entire uncurated corpus published on the next build with no error. Exclude both
  prefixes, or keep staging outside the walked root entirely. Prove it with a
  guard page: write a staging file marked `status: published`, build, and assert
  its output directory does **not** exist. Assert the absence of the built
  artifact, never the presence of the rule in the source.
- `theme.json` holds every visual token (colour, radius, type scale, layout width, density, motion).
- `assets/wiki.css` references only CSS custom properties — zero literal colours outside the `:root` fallback block.
- `build.mjs` (zero dependencies) renders Markdown → HTML, emits the token block as an inline `<style>` placed **after** the stylesheet `<link>` so first paint is themed (no flash) without the sheet's `:root` fallback winning the cascade (see pitfall 5), and copies assets + a `search-index.json`.
- `assets/wiki.js` re-applies tokens at runtime from `localStorage`, and powers an in-page `/theme-editor/` with live preview + copy-the-JSON-out.

Keep the build dependency-free: an `npm install` is a supply-chain and disk cost for a site that is just Markdown → HTML.

**Self-host fonts; never link a font CDN.** Download the family (Google Fonts
serves them from `raw.githubusercontent.com/google/fonts/main/ofl/<family>/`)
into `assets/fonts/`, declare `@font-face` with `font-display: swap`, preload the
one or two faces used above the fold, and **ship the OFL licence file alongside
them** — an OFL font redistributed without its licence is a compliance defect,
not a nicety.

## Deriving the design from a live reference

Measure, never guess. Fetch the reference from its **origin** (the upstream port behind nginx) rather than the public domain, which is usually behind Cloudflare:

```bash
curl -s http://127.0.0.1:<port>/ -o /tmp/ref.html
# palette, type, radii actually in use
grep -oE '#[0-9A-Fa-f]{6}' /tmp/ref.html | sort | uniq -c | sort -rn | head -15
grep -oE 'font-family:[^;"]{2,90}' /tmp/ref.html | sort -u | head -4
grep -oE 'border-radius:[^;"]{1,20}' /tmp/ref.html | sort | uniq -c | sort -rn | head -6
```

Confirm you sampled the right surface by the `<title>` and hero `<h1>` text, not by port name.

### When the reference is someone else's public site

You cannot reach an origin port for a third-party reference, and a walled site
answers automation inconsistently: `curl` returns `502`/`403` from bot
protection while a real browser loads the page fine. A `502` from curl is a
**bot wall, not an outage** — do not conclude the reference is down, and never
substitute guessed values for the ones you could not fetch.

Measure computed styles through the browser instead, which is also the only way
to see what CSS actually won:

```js
// per element: getBoundingClientRect + getComputedStyle
{ w, h, bg, color, fs, fw, ff, pad, radius, border, display,
  cols /* gridTemplateColumns */, gap, lh, float }
```

Read the **resolved** `border` and `font-family` rather than the source, and
extract raw HTML separately for structure and content (a reader proxy such as
`r.jina.ai` returns readable Markdown when direct fetch is walled). Name the
selectors in your report so the next session can re-measure rather than
re-guess.

## Pitfalls (each cost a rebuild)

1. **A Markdown renderer that escapes raw HTML turns every card/callout into visible source.** Implement the CommonMark type-6 rule: a line starting with a block element (`<div`, `<section`, `<table`, `<p`…) passes through verbatim until the next blank line. Verify after building: `grep -c '&lt;div' dist/index.html` must be 0.
2. **Wide tables break 390px layouts** even inside `minmax(0,1fr)` grid tracks. Wrap every `<table>` in `<div class="table-wrap">` with `overflow-x:auto`, then prove it: `document.body.scrollWidth === document.documentElement.clientWidth`.
3. **A local static server locks the output directory on Windows** (`EPERM` on `rmSync(dist)`). Kill the server's tracked session before rebuilding; do not blanket-kill interpreters (the gateway is one).
4. **Cached CSS lies during visual QA.** Set `Network.setCacheDisabled` or append `?v=N` before measuring overflow, or you will chase a bug you already fixed.
5. **Keep the `:root` fallback block in the stylesheet, and emit the generated token block AFTER the stylesheet link.** Those two requirements look contradictory and the naive order silently breaks theming. An inline `<style>` placed before `<link rel="stylesheet">` has equal specificity to the sheet's own `:root` block, and the later source wins — so **every token in `theme.json` is ignored** with no error, no warning, and no visual clue beyond "the value I changed did nothing". Verify the token actually reaches the document rather than trusting the build:

   ```js
   getComputedStyle(document.documentElement).getPropertyValue('--max-width')  // must equal theme.json
   ```

   Repeat with the one property you just edited. A token pipeline whose values are never read is indistinguishable from a hardcoded sheet until you check this.
6. **A CDN will serve a stale `wiki.js` after you redeploy.** The HTML updates, the script does not, so every interaction silently dies while the page looks fine locally. Content-hash asset URLs at build time (`/assets/wiki.js?v=<sha256[:10]>`) so a new build is always a new URL. Cloudflare ignores query strings for some cache rules, but a changed query on an uncached path is still a guaranteed miss.
7. **`[hidden]` loses to `display: grid`.** Any component with an explicit `display` value ignores the `hidden` attribute; add `[hidden] { display: none !important; }`. Filters that "do nothing" usually mean this.
8. **Filter controls placed outside the list container will not bind** if the JS scopes the query to the container. Query `document` for the controls, scope only the rows.
9. **A palette that searches before its index fetch resolves returns zero results.** Keep the promise, and when it settles re-render if the input already has text.
10. **Verify interactions against the deployed URL, not just localhost.** Filtering, search and palette are exactly the parts a stale asset or a CDN rewrite breaks, and localhost cannot show that.
11. Rank search by title match, then term frequency, then a section boost; otherwise the landing page wins every query because it mentions every word once.

## Download links must be per-file, not per-project

A release page that sends every jar to the CurseForge project page is wrong even though every link resolves. Each row needs its own file URL:

```
https://www.curseforge.com/minecraft/mc-mods/<slug>/files/<fileID>
```

Get the authoritative `fileID -> fileName` map without the API token:

```text
https://api.cfwidget.com/minecraft/mc-mods/<slug>?cachebust=<epoch>
  -> urls.curseforge  (project page)
  -> files[].id / .name / .versions   (every published file)
```

Filter by version suffix, join to the local jar manifest by filename, and store `cf_id` + `url` per file in the content JSON. Then verify the deployed page by parsing each `.file-row` link, extracting the id, and asserting `cfwidget.id -> name == row filename`. That is a real identity check; clicking through is not, because CurseForge pages are Cloudflare-walled and hang automation.

## Keep release facts in one data file

Per-mod release facts — version, release date, schema, project links, the file list
(`mc`, `loader`, `file`, `size`, `sha256`, `file_id`, `url`) and the changelog
entries — live in **one JSON file per mod** (`content/data/<slug>.json`). The page
renders counts, badges, the version matrix and the file table from that file.

- **Never hand-type a count in prose.** "Thirteen jars" written into a card blurb,
a page description and a body line drifts on the next release and is invisible to
the build. Derive it (`files.length`), or if prose must carry the word, spell the
number out and `grep -rn 'Thirteen\|Fourteen\|Thirteen jars' content/` after the
edit — every copy has to move together.
- **Adding one artifact is one data edit plus the pages it touches:** append the file
entry (with its published `file_id`/`url`), add the matrix cell, refresh the count,
and add a changelog line that says plainly whether behaviour changed. A packaging
addition must say *packaging only* — the version number denotes code, not bundles.
- **`dist/` is stale until the build runs.** Grepping the generated HTML before
`node build.mjs` reports the previous build and looks like a failed edit; build
first, then assert on `dist/`.

## Gates before showing the owner

```text
build → every route 200 → 0 broken internal links → 0 escaped HTML →
body.scrollWidth == clientWidth at 390px and desktop → interactions proven on the LIVE url →
vision_analyze the screenshot
```

A green build proves none of the visual properties; only the screenshot review does. Huge full-page screenshots time out the vision call — capture the viewport scrolled to the section instead.

## Deploy shape

Copy `dist/` over the vhost root with a timestamped backup of the previous tree. No service, no restart, and the rollback is the backup directory.
