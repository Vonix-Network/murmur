# Paid marketplace UI templates: licence, extraction, and use

When the owner supplies a ThemeForest / Envato / CodeCanyon / marketplace template as a design reference, the first deliverable is not a design — it is a licence determination. Getting this wrong either ships a licence violation or needlessly discards a legitimate reference.

## Read the licence certificate before the code

Marketplace downloads usually ship a `*-license.pdf` beside the archive. Extract it before anything else:

```bash
pdftotext <item>-license.pdf - | head -40
```

What it tells you, and what each field decides:

- **Licence type.** `REGULAR LICENSE` covers **one end product** for a single application and does **not** permit redistributing the item or its assets as a template, asset library, or component pack. `EXTENDED LICENSE` is the variant that permits a product sold to end users.
- **Licensee name** — confirm it is the owner or the owner's entity, not a reseller.
- **Purchase date / item ID** — the audit trail if usage is ever questioned.

If `pdftotext` is unavailable, fall back to inflating the PDF streams with python `zlib` over `stream…endstream` blocks and reading the text layer.

## The decision rule

| Situation | Action |
|---|---|
| Regular licence, owner wants the look | **Reference only.** Re-express layout, spacing, colour system and interaction patterns in the project's own CSS/HTML idiom. Copy no files. |
| Regular licence, owner wants literal reuse | Owner licensing decision — surface it, do not assume it. |
| Extended licence, single end product | Vendoring permissible within that product; still record the licence in the project's third-party notices. |
| Project `NOTICE`/README claims "no vendored third-party source" | Vendoring **falsifies an existing claim**. Either the claim changes with the owner's decision, or you re-express. Never silently break it. |

Vendoring a Bootstrap-based admin template also drags in ~89MB of plugins and a second design system. Even where the licence permits it, re-expression is usually the better engineering choice for an existing product with its own identity.

## Extraction recipe (Dropbox folder share → usable files)

A Dropbox **folder** share (`/scl/fo/…`) returns a zip of zips. Convert `dl=0` to `dl=1`, then unpack in two layers and keep only what you need:

```bash
curl -sSL --max-time 180 -o ref.zip "<share-url>&dl=1"
python3 -c "import zipfile; z=zipfile.ZipFile('ref.zip'); [print(n) for n in z.namelist()]"
```

Inspect the inner archive's layout before extracting — these bundles often carry 25k+ entries with `documentation/` and `.DS_Store` noise:

```python
import zipfile, collections
z = zipfile.ZipFile('inner.zip')
tops = collections.Counter(n.split('/')[0] for n in z.namelist())
```

Then extract **only** source-bearing paths (`*.html`, `*.css`, `*.scss`, `*.js`, `*.json`) into a scratch dir, preserving relative structure so relative asset links stay readable. Extract the `src/scss` tree too — the SCSS variables are where the real design system lives (colour ramps, layout dimensions, dark-mode derivation), and the minified `app.min.css` is unreadable by comparison.

**Delete the large archives after extraction.** A 140MB bundle inflates past 200MB; on a disk-tight host keep only the extracted source tree (a dist+src subset is typically ~100MB) and reclaim the rest immediately.

## What to actually take from an admin template

Read these, in this order, and write down the pattern rather than the markup:

1. **Shell layout** — `#app` → fixed header (height) + collapsible sidebar (width, collapse class, mobile toggle) + content. Record the dimensions and the collapse mechanism; they are the transferable part.
2. **Theme variable system** — `src/scss/_variables.scss` and `_variables-dark.scss`. Note how the grey ramp is derived (`mix(#fff, $gray-500, 60%)` style) and the semantic accent set. This is what makes a dark theme coherent.
3. **The one page closest to the actual need** — e.g. a file-manager page for any tree+detail hierarchy: `file-tree` / `file-node` / `file-icon` / `file-text` / `file-info` / folder caret, with a detail pane. Count the structural classes to understand the pattern's granularity before designing your own.
4. **Form and confirmation patterns** — modal forms, destructive-action confirms, toast feedback.

Do **not** take: the plugin bundle, the demo content, the font stack, or the brand identity.

## Reporting to the owner

State the licence, the licensee, and the resulting constraint in one line before any design talk. The owner cannot make a licensing call he does not know he is making — and "I treated it as reference-only because the licence is Regular" is a decision he can reverse, while silent vendoring is not.
