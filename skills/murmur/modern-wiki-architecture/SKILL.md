---
name: modern-wiki-architecture
description: Use when building or upgrading a wiki/docs site.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: creative
tags:
  - wiki
  - docs
  - information-architecture
  - design-tokens
  - search
  - llm-export
---

<!-- provenance: hermes-oro:creative/modern-wiki-architecture sha256:ae0c51779d68bedf; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Modern wiki architecture

## When to use

A wiki, docs site, knowledge base, product manual, or mods/plugins catalogue
must be designed, built, or upgraded — especially when it will be published and
therefore has to survive a rendered review rather than just a build.

For Vonix Minecraft wiki surfaces, use https://www.minecraft-guides.com/ as the
visual and information-architecture benchmark. Measure the live reference and
recreate its useful structure in Vonix's own system; never copy its branding,
assets, wording, or exact identity.

Use when a wiki, docs site, knowledge base or product manual must be designed or
upgraded. Companion to `token-themed-static-wiki` (implementation mechanics);
this skill is the *what* and *why* — IA, feature set, token taxonomy, search and
Measurable reference detail: `references/modern-wiki-patterns.md`. For a runtime rewrite that must preserve an approved wiki UI while moving to Rust/Axum, follow `references/rust-axum-wiki-migration.md`.
When the visual result has to look premium rather than merely correct, run
`premium-web-ui-pass` on top of this skill — it owns the measurable design loop.

## The three reference models (measured, not assumed)

| Reference | Stack | What it models |
|---|---|---|
| `doku.bitorbit.biz` (Doku) | WordPress theme + companion plugin | The ceiling: 4 taxonomies, 8 purpose-built blocks, client-side full-text search, print + WCAG 2.1 AA, per-page Markdown export |
| `pixdocs.pixfort.com` | WordPress theme | The hub: "Help Docs" landing with Popular Articles, search-first entry, version chips |
| `jekyll-knowledge.netlify.app` | Jekyll + Tailwind + Alpine + simple-jekyll-search | The floor: static, section hubs with article counts, zero-service search, no dark mode |

Rule: a wiki is a **content model + navigation model + token layer**, not a page
template. Get those three right and any stack can render it.

**A game/community wiki is a different visual language from a docs site, and the
docs instinct is the most common reason a wiki gets rejected as "a generic docs
template".** Before styling one, load
`references/game-wiki-design-language.md` — a measured docs-vs-game-wiki delta
table (container, borders, radii, type sizes, home anatomy), the 3px-black-border
rule that carries most of the signal, and the gates that make "dense" testable
rather than aspirational.

## Content model (copy this taxonomy)

Four independent axes; conflating them is the #1 structural mistake.

- `category` — section grouping. Drives the sidebar. One per doc, sub-categories
  collapse into the parent's group.
- `version` — a **label** on a living doc, not a snapshot. One doc may carry
  several versions; genuinely divergent content means duplicate the doc.
- `product` — only for multi-product sites; filters the search index.
- `tag` — free-form, rendered as chips at the article foot.

URLs: `/docs/{slug}/` and `/docs/{parent}/{slug}/` for child docs. **Category is
not part of the address** — that way re-organising the tree never breaks links.
Listing surfaces are separate (`/doc-category/{slug}/`, `/doc-tag/{slug}/`) and
reuse the docs shell with a browse rail in place of the TOC.

## Navigation model

- Left rail = generated from categories + `menu_order`, not from a hand-built
  menu. Auto-build first; allow a manual override only as an escape hatch.
- Parent/child docs nest in the rail as collapsible sections; the section holding
  the current page is expanded, everything else collapsed. Same URL ⇒ same tree.
- Right rail = "On this page" from H2–H4 (start at the page's own first level,
  configurable depth), with an IntersectionObserver scroll-spy. While reading
  under a heading the list omits, keep its parent highlighted.
- Breadcrumb runs Home → Documentation → Category → Parent → Page. It is part of
  the article shell, not an optional widget.
- Header menus: 3 levels max, deeper belongs in the sidebar. A branch 3 levels
  deep renders as a **mega panel** (columns), 2 levels as a plain dropdown. Every
  parent needs a chevron *button* separate from the label so touch and keyboard
  can open it without following the link.
- Below the widest breakpoint the left rail becomes a drawer that also carries
  the primary nav and the version switcher; the right rail becomes a right-hand
  panel. Drawers behave as dialogs: focus moves in, Tab stays in, Esc closes and
  returns focus to the trigger.
- **Cap the rail.** An auto-generated sidebar is correct at forty pages and
  catastrophic at a thousand: listing every article in every page's nav inlined
  the whole corpus into each response (a home page at 560 KB, of which almost all
  was navigation). Show a short list per group — the current page, featured
  entries, and a handful more — then one `All N →` link to the category listing.
  Assert the rendered page size, not just that the nav exists.
- **Group a large listing by its natural parent** rather than rendering one flat
  list. A category page that renders 1,100 rows is a 96,000-pixel scroll with no
  way to orient; grouping by pack/section helps, but a per-group cap is not a
  browse solution by itself. Every index must expose on-page filter/search, stable
  sort, and pagination (or an equivalent progressive “load more” with a truthful
  result count); never tell a reader to “use search” as the only way to reach the
  rows hidden by a cap. Keep the complete result set available to the control,
  but do not inline thousands of fully rendered cards into the initial HTML when
  a compact data payload plus paged rendering can preserve the same browse
  semantics and sharply reduce parse/layout cost. Derive the grouping key from
  the slug family when the frontmatter does not carry it — a `pack` field left
  empty on every page silently disables the grouping you just added. Normalize
  equivalent keys before grouping (`stone-block-4` and `stoneblock-4` must be one
  bucket), and render the display label from a canonical label map rather than
  from a raw slug.

## Subject-first game-wiki information architecture

For a game or modpack wiki, organize the primary experience around the subject a
player is playing, not around the storage type of the article. Make each major
modpack and major mod a self-contained hub; keep Mods, Modpacks, Guides, and
Reference as secondary browse/index surfaces rather than the only top-level
organization.

- A **modpack hub** owns Overview, Mods, Items, and Quests views. Its Mods view
  must list that pack’s installed mods with filter/search, stable sort, and
  pagination; a pack page that describes the pack but cannot browse its own mods
  is incomplete. Build that directory as the union of published mod pages and
  validated manifest/list rows, then deduplicate by canonical target slug or mod
  ID. Never use a fallback such as `published || extracted`: it silently drops
  the manifest-only tail whenever even one standalone page exists. Label
  manifest-only rows honestly and do not invent standalone links for them.
- A **mod hub** owns Overview, Wiki, and Items views. Add Tracker, Similar, or
  Community only when those collections are real; never render empty decorative
  tabs.
- Use tabs as accessible route-backed navigation, not JavaScript-only state: the
  current tab has a stable URL and `aria-current`/`aria-selected`, the overview
  remains a normal deep link, and the server-rendered fallback still exposes the
  content.
- Add item-level pages under the owning mod/pack context when registry data is
  available. Show the canonical registry ID with copy, recipes or an honest empty
  state, sibling links, and deterministic previous/next navigation; do not generate
  hundreds of thousands of fake or placeholder Markdown files just to inflate
  coverage.
- The contextual sidebar should replace the global sample on a hub page: show the
  active subject’s full bounded tree, filter it locally, expand the current branch,
  and mark the current page. Keep the persistent/sticky behavior and global escape
  hatch; do not regress keyboard search to achieve this.
- Treat quest chapters as children of their pack hub, not as a peer content type in
  the public “Browse by type” taxonomy. When the owner requires hub-only quest
  navigation, exclude them consistently from global type/category/search/llms
  indexes; expose them through the pack’s Quests view and retain direct routes only
  when that route is an intentional requirement.
- Dedupe before rendering. Choose one canonical page for a subject, preserve old
  inbound URLs with an alias/redirect where possible, and merge the stronger
  verified content into the canonical page rather than showing two cards with
  different descriptions.
- Derive every hero, section, type, hub, and index count from the exact same
  published collection that renders the rows. Exclude drafts and duplicate aliases
  consistently; a count that comes from a second query or hand-written prose will
  drift and destroy trust.
- Treat external project metadata as a local, read-only enrichment seam: resolve
  the page’s existing project URL/ID during a separate sync, cache the normalized
  result in-repo, and make page rendering consume only that cache. A page view
  must not call the provider, require an API key, or expose credentials. Preserve
  honest fresh/stale/missing/error states; enforce provider image-host allowlists;
  and reject protected project IDs and slugs before indexing or rendering, even
  when a malformed cache record would otherwise match by page slug.
- For CurseForge/CFWidget-backed icons, make refresh an explicit operator command,
  not a request-time side effect. Parse project references from frontmatter plus
  validated body URLs, refresh into an atomic manifest/cache, validate HTTPS,
  image signature, content type, size, safe slug/path, and symlink/traversal
  constraints, then render only local icon routes. Mechanically compare published
  pages, discovered references, manifest entries, unresolved references, and
  rendered local icon URLs; a successful fetch count alone does not establish
  coverage. Keep pages without a valid project reference on an honest no-icon
  fallback, assert zero remote image sources in generated article HTML, and install
  the cache/manifest through the same canonical content deployment path as the
  Markdown corpus.
- Build the right-rail TOC from the same structured sections as the article shell,
  then append generated sections such as Questions/FAQ when they are rendered;
  otherwise the TOC silently lies about a visible section.

## Responsive table (borrow verbatim)

`≥1101px` three columns (rail · article · TOC) · `901–1100px` two columns, rail
becomes drawer and the article absorbs its width · `≤900px` single column with
both rails as panels. Article width token drives everything else so the article
and the TOC always meet exactly.

## Token layer (the customization guarantee)

Every visual value is a CSS custom property inlined into `<head>` at build time
so first paint is themed (no flash). Groups and the invariants that make a
re-skin safe:

- **Color**: `--color-bg`, `-bg-secondary`, `-bg-code`, `-text`, `-text-muted`,
  `-text-dim`, `-text-heading`, `-text-code`, `-border`, `-border-subtle`,
  `-accent`, `-accent-hover`, `-on-accent`, `-link`.
  Invariant: `-bg-secondary` must stay on the **same side** of `-bg` as shipped
  (darker in light, lighter in dark) or floating panels read as sunk in.
  `-text-dim` is the stronger secondary, `-text-muted` the quieter — further from
  the page surface, not closer.
- **Callouts**: `--color-note` (a tint of accent), `-tip`, `-warning`, `-danger`,
  `-info`. Colors must flip with the scheme; a custom hex does not, so pair any
  custom block background with a custom text color and check both schemes.
- **Type**: `--font-sans`, `--font-mono`, a px interface scale (`--text-2xs` …
  `--text-lg`) plus rem article scale (`--text-body`, `--text-h1..h6`). Interface
  text in px so it stays put against the chrome; article text in rem so it obeys
  the reader's base size. Code sits ~0.5px above base because monospace reads
  smaller.
- **Geometry**: `--radius-sm|md|lg` (only three — square everything off in one
  place), `--shadow-panel|overlay|drawer` (dark mode needs *heavier, wider*
  shadows than light), `--width-article|sidebar|rail|content|nav`, `--gutter-bar`,
  `--space-block`.
- **Derived, never hand-set**: content frame = article + sidebar + rail; header
  width = frame + 2×gutter. Set them by hand and the columns stop meeting.
- **Motion**: exactly two durations — `--duration-quick` (~.12s) for control
  feedback, `--duration-panel` (~.25s) for arrivals. Honor
  `prefers-reduced-motion` by removing movement but keeping color fades.
- **Icons**: one set (Lucide), shipped as inline SVG data-URI `--icon-*` tokens
  used as **masks**, so icons inherit text color and follow the scheme with no
  per-icon rule. Tinted logo = mask + `--color-accent`.
- **Nav rows**: height comes from padding alone (`--nav-row-pad`,
  `--nav-row-leading`), so wrapped titles space evenly. Keep
  `2×pad + leading×size ≥ 32px` for the touch-target minimum.

## Search spec (client-side, no service)

- Build a static index at build time; fetch on first focus, hold in memory for
  the page, never persist between loads. No per-keystroke round trip.
- Index **full text**, not titles/excerpts. Protected/private pages contribute
  title only.
- Chunk large sites (~150 docs per chunk), show "Still indexing…" until all
  chunks land so a partial set is never mistaken for complete.
- Invalidate the index on content change — a stale index is a silent failure.
- Rank: title match > term frequency > section boost, else the landing page wins
  every query because it mentions everything once. Give the title and URL path a
  large weight, headings a medium one, and demote the landing page explicitly
  unless the term is in its title.
- **Index inline-code CONTENT, not just prose.** On a technical docs site the
  code spans (`config` keys, CLI flags, permission nodes, jar names) are the
  highest-value terms in the corpus and also the ones a reader is most likely to
  paste into the box. Strip the backticks, keep the token.
- Result row shows title, section breadcrumb, excerpt. `⌘K`/`Ctrl+K` opens it;
  ↑↓ move, Enter opens, Esc closes; the mouse highlight and the arrow highlight
  must be the same single selection. Enter with nothing selected → full results
  page (also the no-JS path).
- Announce results as a combobox so screen readers hear the count.
- **A default result list keyed on a `popular` flag is empty the moment nothing
  sets that flag.** Curated imports never carry popularity, so every new page has
  `popular: 0` and the panel opens blank — which reads as broken search. Fall back
  to a stable derivative set (shortest path, then title) when no entry is flagged.
- **Budget the index against the corpus, and measure the load.** Per-entry body
  text dominates payload: 20 KB × 1,300 pages is a 5 MB index that takes ~2s to
  fetch and parse, longer than a UI will wait. Slice per-entry text to what
  ranking and the excerpt actually need (~700 chars), serve it compressed, and
  check the wire size rather than the file size. A verifier that waits a fixed
  900 ms for the index is asserting a threshold, not the product — make it poll
  for the index-ready state with a bound.

## Blocks worth shipping

Code block with language + filename + line numbers + collapsible + soft-wrap and
**highlighting pre-rendered at build time** (no highlighter JS on the client);
callouts in 5 variants (note/tip/warning/danger/info); tabs and tabbed-code with
**cross-block language sync persisted in localStorage**; numbered step procedure
with CSS-counter badges; API parameter table; accordions on native
`<details>/<summary>`; card grid; Mermaid diagrams redrawn on theme change.

## Article shell (when the bar is "as good as that wiki")

A third-party reference wiki sets the bar through its **article shell**, not its
palette. Every article carries, in this order: lead summary → infobox → image
slider → structured sections → FAQ → "mentioned in" → prev/next. Ship every one
of them **from data** (frontmatter + computed collections), never as prose
repeated by hand per page.

- **Lead summary** from a frontmatter `summary` field, rendered under the H1. It
  is also what a search hit and a `llms.txt` line show, so it must read
  standalone — do not write "as described above".
- **Infobox**: glyph, title, and key/value rows. Give the canonical identifier a
  **copy button** — pasting a mod id, config key or command is the most common
  thing a reader does on a technical page. Version/loader/address/limits belong
  here, not three paragraphs down.
- **Image slider** under the title: captioned and credited *per image*, keyboard
  operable, swipeable, dots + counter. An **empty slider slot is the correct
  state** when no real screenshots exist — never fill it with synthetic art,
  renders, or a stock placeholder (see the image policy below).
- **Collapsible FAQ** from a frontmatter array, native `<details>/<summary>`.
- **"Mentioned in"** computed from inbound links plus an explicit override list.
  A backlink list typed by hand is stale within a week and silently wrong.
- **Prev/next** from the category's own ordering, so the footer agrees with the
  sidebar rather than a separate hand-kept sequence.
- **Updated date + read time** derived (word count ÷ ~220), never typed.

Any aggregate shown on a hub card or home stat — article count, image count,
"7 worlds" — must be computed from the same collection the listing page renders
(pitfall 1).

**A published page count is not a progress metric, and reporting one as the
result invites a correction.** "2,134 pages live" says nothing about whether any
of them is good. The number an owner actually wants is the split: how many are
at standard, how many are drafts awaiting curation, and why each draft is not
publishable yet. Publish to a bar, never to a target — a corpus padded to look
large is the same rejection as a raw import, arriving later and costing more
trust to undo.

Turning an existing corpus into curated pages (staging that cannot leak, what a
converter may and may not do, verifying pages against real artifact contents,
and why a thin page is a draft rather than a short published entry) is
`references/kb-corpus-conversion.md`. Read it before writing any bulk converter:
the default mistake is a raw import that reads as slop.

## A management surface is part of "the wiki", not an afterthought

A wiki that a curator maintains needs its own admin surface, and the gates on it
are the rules of the wiki made executable. Ship it with the first pages, not after.

Screen (in order, all server-side):

1. **No wiki login and no wiki user store.** Resolve identity against the network's
existing provider and show, for an anonymous visitor, a link to the account flow —
*not* a password form. A second login forks identity and is the failure the platform
already paid for once.
2. **Distinguish signed-out from not-authorized.** `401` with a sign-in route for
anonymous, `403` naming the signed-in user for a non-admin. A single "denied" merges
two different problems into one unhelpful page.
3. **Admin status comes from flags the provider already publishes.** Do not invent a
parallel role model in the wiki.

Content controls that must refuse, not default:

- **A page cannot publish without a summary.** Refuse with a validation error; a
  silently defaulted summary is the lead line every listing and search hit shows.
- **A bulk `.md` drop cannot publish by accident.** An uploaded file lands as a draft
  unless it explicitly declares published status *and* carries a summary. Bulk drops
  are the most likely way an uncurated page reaches production.
- **The image queue refuses any submission whose submitter did not attest to a real
  capture**, and the approve step writes the curator's caption, not the submitted one.
- Show curation state (published / draft / staged / retired) in the list, so an owner
  can see what is queued rather than asking.

Gate it the same way you gate the public site — over real HTTP against a stubbed
identity provider reproducing **both** response shapes, asserting: anonymous→401,
non-admin→403, admin→200, save-then-fetch-the-public-page, publish-without-summary
refused, unpublish **written to disk** (read the frontmatter, not the admin table),
and upload-downgrade. Parsing the admin HTML to prove a state change is a proxy; the
file on disk is the authority.

## Sharing a knowledge store with a live agent

A wiki and a support bot frequently want the same corpus. The invariant is **the
wiki must never sit in the agent's query path** — not "the wiki must be static".
Those are different claims and conflating them blocks a legitimate requirement.

- **If publishing may stay a build step**, make the wiki a build-time renderer
  producing static files. No wiki process exists during an agent query, so it
  cannot slow one down.
- **If the owner requires that adding a page must not need a rebuild or redeploy**
  (a common and reasonable ask), serve the wiki dynamically instead: render from
  the content files per request and memoise the rendered HTML against a content
  signature, invalidated by a file watcher. A warm page is then a hash lookup and
  only a changed file re-renders. This still satisfies the invariant, because the
  requirement was never "no process" — it was "not in the agent's request path".
- Either way, **the wiki must not acquire the agent's database connections.** In a
  shared process that means a separate route and handler with no shared
  connection acquisition; in a separate process it means the wiki never opens the
  KB at all. State this as a hard constraint of the port, not a preference.
- **When the serving path changes, every later fix has to be applied where it
  actually serves.** Moving from a build step to a per-request renderer leaves
  `build.mjs` in the tree still imported for its render functions; editing a route
  there is inert because nothing calls the build at request time. After any such
  migration, grep the serving entry point for each render call you touch and
  confirm the edit reaches it — a green local build proves nothing about a page
  the server assembles in memory.
- **Give the agent something to cite that resolves.** An assistant answering from
  the same corpus typically constructs a public URL per source row (`…/<slug>`).
  Once the wiki owns that hostname, measure the join: how many source slugs
  resolve to a live page. Unresolved slugs are dead citations, which is worse than
  no citation because they read as authoritative. Two cheap wins before telling
  the owner coverage is done — normalise slug differences (underscores from the
  source vs hyphens in the wiki) with a redirect rather than a rename, and treat
  every source row as a page candidate so the tail is visible instead of silent.
- The agent keeps querying the database directly, on its existing indexes, with
  no new proxy, aggregation layer, or ORM hop in between. Adding one to "share
  code" is how a 40 ms lookup becomes 300 ms.
- If the wiki build itself needs the store, run it as a **separate periodic job
  with its own connection**, never as a request-time dependency.
- **Measure the agent's path before and after**, with the same query, and quote
  both numbers. "It should be unaffected" is not evidence.
- **Check for duplicate indexes before adding one.** Group `pg_indexes` by
  `indexdef` and look for near-identical GIN/tsvector indexes on the same table:
  three FTS indexes where two are byte-identical is triple the write cost for
  zero read benefit, and on a small box that is cache pressure the agent's
  queries pay for. Report it; do not silently drop one — dropping a production
  index is a DDL change requiring explicit owner authority.

## Image policy (real captures only)

When a wiki invites community screenshots, two rules are non-negotiable and both
belong in code, not in a contributor guideline:

- **Nothing goes public without approval.** Submissions land in a queue directory
  *outside* the content tree, so no build can pick one up by accident. Only an
  explicit approve writes an entry into the article's image manifest.
- **No AI-generated, rendered, or placeholder imagery — anywhere**, including
  filler for an empty slider. Enforce at three points: the submit form requires
  an attestation, `approve` refuses without it, and the **build** refuses to
  render an approved entry whose declared origin looks synthetic. An image with
  no caption or no credit is a build problem, not a silent default.

The pipeline design, validation rules and curator commands are in
`references/community-image-pipeline.md`.

## The non-negotiable modern feature: agent-readable docs

Every article must exist as Markdown at a machine URL, with the rendered page
offering *Copy as Markdown*, *View as Markdown*, and *Open in Claude/ChatGPT*
deep links that pass that URL. Doku does this per doc: frontmatter
(`title`, `slug`, `tags`) + the article body, at a stable endpoint. A wiki without
this is invisible to the LLM workflows readers now use.

## Also required, and always skipped

- Dark/light/system **three-position** toggle: inline `<head>` script applies the
  saved choice before paint; "system" is a real destination that keeps following
  the OS; works with no JS. Default is a default for new visitors, never an
  override of a returning reader's choice.
- Print stylesheet: hide rails + controls, single column, drop backgrounds, but
  keep callout titles/rules colored, print accordions **open**, append link URLs
after link text.
- Heading anchors as real links (hover icon, Ctrl-click, keyboard focusable,
  copy → checkmark + polite live region).
- Helpful/not-helpful vote: one click, localStorage prevents a second vote,
  results private to admin (public scores invite gaming), rate-limited per page,
  hidden on drafts/private pages.
- Accessibility floor: landmarks, skip link, ARIA labels, visible focus rings
  (including the hover-revealed anchor), keyboard-scrollable overflow for wide
  code/tables, ≥24px targets (32px for nav rows), AA contrast in both schemes.

## Pitfalls

1. Writing prose counts ("thirteen articles", "6 planned") instead of deriving
   them — they drift on the next release and no build catches it. This bites
   hardest on a **summary card beside a detail page**: the card keeps its
   hand-typed figure while the page grows to ten times as many items, and a
   reader who spots the mismatch stops trusting every other number on the site.
   Compute the card's count from the same data structure the detail page renders,
   or have it link with no count at all.
2. Deep header menus. Beyond 3 levels navigation gets unusable; push depth into
   the sidebar.
3. Category in the URL. Re-organising breaks every inbound link.
4. Treating a version tag as a snapshot — readers of "v2.0" silently get edited
   v2.0 content later.
5. A highlighter, search library or icon font loaded from a CDN at runtime when
   the build could have pre-rendered it. It is both a supply-chain and a
   stale-asset risk.
6. Assuming a green build proves the visual properties. Only a screenshot review
   at 390px and desktop, plus interaction checks on the *deployed* URL, do.
7. **A search box with no input listener passes as working.** Opening the panel
   pre-fills a default result list, so a screenshot, a `results.length > 0`
   assertion, and a human glance are all indistinguishable from a working search.
   Assert that a narrow query CHANGES the hit count and that a nonsense query
   returns zero — otherwise you ship a control that only ever shows the first
   eight pages.
8. **Truncating the index body loses exactly the deep identifiers readers search
   for.** A per-entry `[:4000]` slice is invisible because early sections still
   hit; keys defined halfway down a long page never match. Index the full body.
   When something "cannot be found" but is visibly on the page, check the
   extraction before touching the ranking.
9. **Long inline-code tokens force page-level horizontal scroll.** One
   `config/vonixguardian/worlds/<world_key>.json` in prose exceeds a 390px
   viewport and pushes `body.scrollWidth` past `clientWidth`. Set
   `overflow-wrap:anywhere` on `code` and reset it to `normal` on `pre code`,
   where the block already scrolls on its own.
10. **An accent colour legible as a UI tint is not legible as text.** A bright
    teal measured 2.32:1 — fine as a fill or border, failing AA on every link,
    active nav row, and TOC item. Keep two tokens: a saturated accent for fills
    and borders, and a darker `accent-strong` wherever the colour carries words.
    Callout titles fail the same way; a mid-tone warning amber sat at 3.95:1.
11. **A header that fits at 1440 does not fit at 390.** Brand + version chip +
    search + repo link + theme toggle overflows by over 100px once the rail
    collapses. Hide the version chip and the repo link below ~560px, tighten the
    remaining gaps, and assert the header's own right edge, not just the body's
    scroll width.
12. **The internal-marker scan fires on legitimate content vocabulary.** A page
    that legitimately labels work status `TODO` / `FIXME` / `XXX` trips a
    scaffold-leak check and blocks the publish for the wrong reason. Pick a
    status vocabulary that cannot collide (`OPEN` / `NEEDS TEST` / `FIXED`), or
    scope the marker scan to exclude the page that defines the vocabulary. Do not
    weaken the check globally — it is catching real placeholder leaks on every
    other page.
13. **A new nested page silently loses relative links.** `[x](install/)` written
    on `/mod/next-update/` resolves to `/mod/next-update/install/`, which 404s
    while the author's mental model says it points at `/mod/install/`. Write
    root-absolute hrefs (`/mod/install/`) in every page that is not at the docs
    root, and let the link gate catch the rest — it does, but only if you run it
    before publishing rather than after.
14. **A queue whose writer and reader disagree about record layout reads as
    empty, and empty looks like "no submissions".** A per-id directory holding
    `submission.json` plus its payload is the right on-disk shape, but a reader
    that globs the top level for `*.json` finds nothing and reports zero. Build
    the reader test from a record the **writer actually produced** — post a real
    submission through the real endpoint, then list — never from a fixture you
    hand-wrote to match the reader. Add a legacy-flat-record branch so an older
    queue is not silently invisible either.
15. **A dev/helper server that answers `000` with an empty log never bound.**
    `server.listen(...)` followed by `process.exit(0)` — or any unconditional
    exit after the listen call — kills the process before it accepts a
    connection, and the symptom (curl `000`, no error, no log line) reads like a
    firewall or a wrong port. Confirm the process is still alive and check its
    log before debugging the network.
16. **"Make it feel like X" is a measurement task, and a rejected visual is a
    data problem before it is a taste problem.** Before restyling, open the
    named reference in a real browser and read computed styles per element —
    container width, sidebar width, article width, gap, `border` **width and
    colour**, `borderRadius`, `fontSize`, `fontFamily`, grid `gap`. The recurring
    cause of "sparse, generic, placeholder" is concrete and measurable: hairline
    borders instead of chunky black ones, 16px body instead of 15px, a 1560px
    container with a 34px gutter instead of 1200px and 24px, and a hero of
    floating stat cards where the reference has 3-up numbered tiles. Rebuilding
    from an *impression* of the reference reproduces the same rejection.
17. **A rejected design must not be iterated on in place.** When the owner
    rejects a look, do not nudge colours and spacing and call it fixed — the
    second submission needs to be a measurable, complete restyle against the
    reference, or the next review costs another round trip and reads as not
    listening. Freeze the rejected look as a known-bad baseline so the successor
    can be compared against it, and say plainly which measured values changed.
18. **`float`-based article infoboxes silently stop floating when the column is
    too narrow**, and that presents as "the layout looks sparse" rather than as a
    bug. Assert the computed `float` and the infobox's horizontal offset from the
    article column, not just that the element exists in the DOM.
19. **A screenshot cannot prove *absence*.** A viewport screenshot is a crop: an
    element that is present but below the fold, behind a collapsed `<details>`, or
    in a lazily-rendered section is invisible to a visual review, which then
    reports "missing" with confidence. Never conclude an element is absent from an
    image — grep the served HTML for it (`curl <url> | grep -o 'href="…"'`) and
    query the DOM. Use screenshots to judge *appearance*, and the bytes to judge
    *presence*.
20. **When a gate fails repeatedly while the feature visibly works, the assertion
    is the suspect — switch to the authoritative source instead of patching the
    test again.** A gate that has been fixed three times without ever going green
    is measuring the wrong thing. Stop editing the assertion, read the state where
    it is actually recorded (the file on disk, the database row, the API response),
    and rebuild the check around that. Scraping rendered markup to prove a state
    change is a proxy that breaks on every harmless markup edit; the artifact is
    the authority. Corollary: a request in a test must carry the same credentials
    the real user would — an unauthenticated call against an auth-gated route
    returns `401` and reads exactly like a broken feature.
21. **A published page can be an unexpanded source template, and it looks like a
    real entry.** A row whose `${mod_name}` / `${mod_version}` placeholders were
    never substituted renders a page with a plausible title and empty claims —
    worse than a 404, because it is citable and wrong. Gate on it: fail the
    content-rules check on any published page containing a `${...}` token, and
    treat "this page is entirely template" as a delete rather than a repair.
22. **A line-substitution command replaces the first occurrence and reports
    success.** Fixing one occurrence of a repeated token on a page with four of
    them leaves three, and the command exits 0 — so a reported fix that "didn't
    take" is usually this. Use the native patch tool for a whole-file replace, or
    replace-all semantics explicitly, then count the remaining occurrences back
    to zero before calling it done.
23. **CSS can load while the rendered wiki is still wrong.** Treat asset delivery
    and renderer output as separate gates: read computed styles and a stylesheet
    rule count, then inspect served HTML for leaked source directives (`:::`),
    malformed tables, and root-absolute internal links that escape the mount.
    Run the renderer over the full corpus and assert zero leaked markers and zero
    unmounted internal targets before relying on a screenshot — styled HTML can
    still look like a missing design when the content renderer emitted the wrong
    structure.
24. **A narrow capture can make a present rail look absent.** Read the browser's
    actual `innerWidth` and `devicePixelRatio` before judging responsive layout;
    if the harness ignored the requested window size, set explicit device metrics
    and recapture at desktop and mobile widths. A screenshot is evidence of the
    captured viewport, not of the viewport the command intended to create.
25. **A static preview can falsely look unstyled when the renderer emits mounted asset paths.**
    If generated HTML references absolute URLs under the application's wiki mount, serve
    the preview under that same mount (or copy an equivalent mount tree) before taking
    screenshots. Check computed styles and stylesheet rule counts before diagnosing a
    design failure; a root-served preview that returns 404 for mounted assets is not
    evidence about the candidate's visual system.
26. **Generated links must be checked against rendered routes, not source files alone.**
    Manifest-derived or draft-target links can point at identifiers with no public page even
    when the corpus loader succeeds. Enumerate every rendered internal href against the exact
    output set; omit non-public links or route them to an honest, published contextual hub
    using a deterministic slug-family fallback, and never claim link closure from source
    presence.

## Gates before showing the owner

build clean → every route 200 → 0 broken internal links → 0 dead anchors on
target pages → search returns hits for a term unique to a deep page AND zero for
a nonsense term → nav click-through lands on the expected page → theme persists
across navigation → TOC scroll-spy tracks → both schemes pass AA on every text
role (read computed `color` against the resolved ancestor background) → print
preview clean → `body.scrollWidth == documentElement.clientWidth` at 390px,
768px, and desktop with zero element-level offenders outside a scrolling wrapper
→ header's right edge within the viewport → **density assertions pass** (tile
count, grid-fills-column, computed display font, infobox `float`, article column
width — see `references/game-wiki-design-language.md`) → **motion is running, not
merely declared** (two-sample `transform` check on animated elements, and
`prefers-reduced-motion` emulated to prove the effect actually disables) →
screenshot.

Run `scripts/verify_docs_site.py` for the static half of that list (links,
anchors, stub pages, internal-marker leaks, CDN dependencies, search-index
coverage, version agreement); the rendered and interactive half needs a real
browser. Ready-made CDP probes for overflow attribution, per-role contrast in
both schemes, search filtering, nav/theme persistence, and the mobile drawer:
`references/rendered-docs-site-measurement.md`.

Two things make that gate list trustworthy, and both are easy to skip:

- **Run it against the deployed URL, not localhost.** A camera of checks on
  `127.0.0.1` says the build is sound; only the public URL proves the vhost,
  cache headers and asset paths.
- **Negative-control any probe you had to repair.** A check you just fixed to
  stop producing false positives is now unproven. Break one token on purpose,
  rebuild, require the probe to fail naming the expected roles, restore, and
  re-run to green. A gate whose only observable behaviour is `PASS` is
  indistinguishable from one that measures nothing.

Ship the preview before the status prose: when the deliverable is something the
owner can look at, the link and the screenshots are the report, and a reader who
has to ask for a preview has already spent messages on prose about a thing they
cannot see.

When the owner asks to *watch the site being built* — refresh-and-see-progress
rather than a build-deploy cycle per change — stand up a server-side dev instance
per `live-preview-share` § "Server-side dev instance": working copy + watcher
build + loopback port + a `noindex` preview subdomain, with the production
hostname untouched until an approved cutover. Prove the loop with a canary string
in the served bytes before advertising the URL.
