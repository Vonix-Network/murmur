# Measured reference patterns
The three sites below were fetched directly and parsed (HTML + the Markdown
endpoint where one exists). Everything here is observation, not inference.

## Doku — `doku.bitorbit.biz/docs/`

WordPress theme ("Doku") + bundled `Doku Core` plugin. Theme renders, plugin owns
the data — swapping themes loses nothing, which is the correct split for any
CMS-backed wiki.

### Content model
`doc` custom post type, hierarchical (parent/child docs), REST-enabled at
`/wp-json/wp/v2/docs`.

Taxonomies, all flat except categories:

- `doc_category` — primary, drives the sidebar; sub-categories exist but the
  sidebar lists them in the top-level group's block. `/doc-category/{slug}/`
- `doc_version` — version switcher; a label, explicitly **not** a snapshot.
  `/doc-version/{slug}/`
- `doc_product` — multi-product filter. `/doc-product/{slug}/`
- `doc_tag` — chips at the article foot. `/doc-tag/{slug}/`

Ordering: `menu_order` drives prev/next. URLs `/docs/{slug}/`, child
`/docs/{parent}/{slug}/` — category deliberately absent from the address.

### Shell
Three columns: docs sidebar (280px) · article (760px) · "On this page"
(220px). Breadcrumbs + a *Page actions* `<details>` menu sit above the article.
Article foot: tags → "Was this page helpful?" → Previous / Next.

Breakpoints: `≥1101` 3-col; `901–1100` 2-col with the sidebar as drawer; `≤900`
single column, TOC or browse rail slides in from the right. Drawers are dialogs.
Listing pages (index, category, version, product, tag, search, 404) keep the
docs shell but put a **browse rail** on the right: Categories (with doc counts),
Versions (once ≥2), Tags as chips, Products (once ≥2) — sections with nothing to
show are omitted; the current page is highlighted.

### Blocks (8, all under a "Doku" inserter category)
`enhanced-code` (235 Shiki languages, filename label, collapsible, line numbers,
soft-wrap, copy button, highlighted at build; **no highlighter JS on the
frontend**) · `callout` (note/tip/warning/danger/info, editable title,
default-title fallback, inner blocks) · `tabbed-code` (tabs = filenames, one copy
button, ←/→/Home/End, cross-block language sync in localStorage) · `tabs` ·
`step-procedure` (CSS-counter badges) · core `details` styled as accordions
(same `name` ⇒ exclusive) · `api-param-table` (Parameter/Type/Description, mono
columns) · card grid · diagrams (Mermaid, redraws on theme change).

### Search
FlexSearch.js, fully client-side, index fetched from REST on first focus and
held in memory; chunked at 150 docs with a "Still indexing…" line; server-side
cache 1 hour invalidated on any publish/edit/delete or taxonomy change; index
endpoint accepts `?product=` / `?version=`; protected docs index title only.

### Print + a11y (the parts everyone forgets)
Print: rails/controls dropped, single column, backgrounds removed, callout
titles+rule keep their type color, accordions print open, link URLs printed
after the text (except in-page and image links), collapsible code prints in
full, dark-mode print equals light-mode print.
A11y: WCAG 2.1 AA target; landmarks, skip link, ARIA, focus rings, 32px nav rows
/ 24px other targets, AA contrast for body incl. breadcrumbs/TOC/callout titles/
syntax tokens, keyboard-scrollable overflowing code and tables, drawer/panel as
dialogs, search as combobox, polite live region on anchor copy, heading anchor
focusable even though hover-revealed.

### Agent-readable docs
Page actions: *Copy as Markdown*, *View as Markdown*, *Open in Claude*, *Open in
ChatGPT*. Backed by `GET /wp-json/doku/v1/markdown/{post_id}` →
`text/plain; charset=utf-8` returning frontmatter + body:

```markdown
---
title: Features
slug: features
tags:
  - Accessibility
  - Dark Mode
  - Search
  - Versions
---
```

The Claude/ChatGPT links are `?q=` prompts that embed that markdown URL.
Also present: Markdown **importer** (single file or .zip of a folder tree;
folder → category name, `api-reference/auth.md` → "Api Reference") and exporter.

### Token taxonomy (full, from the CSS Custom Properties Reference)

Color: `--color-bg`, `--color-bg-secondary` (chrome + floating panels: header,
sidebar, TOC, dropdowns, search results), `--color-bg-code`, `--color-text`,
`--color-text-muted`, `--color-text-dim`, `--color-text-heading`,
`--color-text-code`, `--color-border`, `--color-border-subtle`,
`--color-accent`, `--color-accent-hover`, `--color-link`, `--color-on-accent`,
`--color-mega-row-hover`, `--color-kbd-bg`, `--color-kbd-border`,
`--color-mark-bg`, `--color-vote-idle`, `--color-param-type`,
`--color-diff-add|add-bg|del|del-bg`. Callouts: `--color-note`, `-tip`,
`-warning`, `-danger`, `-info`.

Fonts: `--font-sans` (DM Sans), `--font-mono` (DM Mono — also article headings
and site title).

Type scale (px interface): `--text-2xs` 10 · `--text-xs` 11 · `--text-sm` 12 ·
`--text-base` 13 · `--text-md` 14 · `--text-lg` 15 · `--text-code` 13.5.
Article (rem): `--text-body` .9375rem; `--text-h1..h6` = 2 / 1.375 / 1.125 / 1 /
.9375 / .875rem.

Radii: `--radius-sm` 4 (inline chips/kbd/inline code) · `--radius-md` 6 (controls,
small panels, callouts, both rails' rows) · `--radius-lg` 8 (code blocks, cards,
pagers, search panel).

Shadows: `--shadow-panel` (dropdowns), `--shadow-overlay` (search), `--shadow-drawer`
(horizontal offset). Dark mode needs heavier + wider values, not lighter.

Widths: `--width-article` 760 · `--width-sidebar` 280 · `--width-rail` 220 ·
`--width-content` = article+sidebar+rail · `--width-nav` = content + 2×gutter ·
`--width-version-max` 160 · `--gutter-bar` 24 (16 <560px) · `--space-block` 20 ·
`--rail-gutter` derived.

Motion: `--duration-quick` .12s · `--duration-panel` .25s.

Nav rows: `--nav-row-leading` 1.4 · `--nav-row-pad` 8px, with the check
`2×pad + leading×size ≥ 32px`.

Icons: Lucide, inline SVG data URIs used as masks — `--icon-chevron-down`,
`-chevron-right`, `-menu`, `-x`, `-table-of-contents`, `-panel-right-open`,
`-search`, `-sun`, `-moon`, `-monitor`, `-link`, `-check`, `-thumbs-up`,
`-thumbs-down`, `-thumbs-up-filled`, `-thumbs-down-filled`, `-folder`,
`-file-text`, `-arrow-left`, `-arrow-right`, `-loader`, `-alert`.

### Helpfulness rating mechanics
Thumb up/down, no reload, localStorage marks the browser's own vote, no public
score (only an admin "Helpful" column), drafts/private/protected show nothing,
cap 30 votes / 10 min per page (filterable), stored as post meta
(`_doku_helpful_up/_down/_pct`).

## PixDocs — `pixdocs.pixfort.com/documentation/`
WordPress theme by Pixfort. The **hub** pattern rather than the reference
pattern: H1 "Help Docs", then Introduction, then **Popular Articles** cards,
search forward in the header, version chips. No breadcrumbs, no per-page markdown
export, no helpfulness widget in the markup. Use it as the model for the landing
page of a large KB (search + popular entries above the category grid), not as
the article template.

## Jekyll Knowledge — `jekyll-knowledge.netlify.app`
Jekyll 4.3.2, Tailwind-compiled `assets/css/style.css`, Alpine.js (collapse),
`simple-jekyll-search`. Section-hub layout: each category shown with an article
count ("Introduction 5 articles", "Code tutorials 4 articles"), article in a
centered column with the tree on the left. No dark mode, no breadcrumbs, no
versions, no print sheet, no agent export.

Lesson: this is the *floor*. A hand-rolled static wiki reaches it in a day and
then stalls exactly where the value is — search quality, taxonomy browse, print,
a11y, agent readability.
