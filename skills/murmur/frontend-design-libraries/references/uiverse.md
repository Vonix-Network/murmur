# Uiverse

## What it is
Uiverse (uiverse.io) bills itself as "The Largest Library of Open-Source UI elements" — a community-built gallery of UI snippets (buttons, cards, loaders, checkboxes, switches, inputs, forms, radio buttons, patterns, tooltips, notifications) where each component is contributed by an individual user and published under a permissive license. It is explicitly a **gallery/copy-paste source, not an installable package** — there is no `npm install uiverse`, no component library API, no design system. Each entry is a single self-contained snippet you preview, then lift the HTML+CSS out of. The site is built as a Remix app and shows a randomized/sortable feed of contributions; counts are in the thousands per major category. (Verified totals captured below from live `window.__remixContext` state on archived pages — most populated categories are buttons ~2,544, cards ~1,362, loaders ~1,139.)

## Tech stack
Each snippet is **raw HTML + CSS**. There is no React/Vue/Svelte wrapping; nothing is shipped as a JSX component. Most submissions are pure CSS (animations, pseudo-elements, gradients, transforms, keyframes — no JS). A small minority of snippets include vanilla JS for interactivity. The site itself exposes two style modes per component when applicable: plain **CSS** and **Tailwind CSS** (the post object carries an `isTailwind: true|false` flag — verified directly in the embedded post JSON on individual component pages, e.g. `elijahgummer/bright-chicken-11` is `isTailwind: true`, while `cssbuttons-io/wonderful-baboon-62` is plain CSS). The site also advertises export targets: "Copy as HTML/CSS, Tailwind, React and Figma" on the homepage hero — Figma export uses a `hasFigmaClipboard` flag visible in post state. No default framework dependency is required to use any snippet.

## How to use it
There is **no install step and no CLI**. Workflow:

1. Browse `https://uiverse.io/elements` (or category pages — `/buttons`, `/checkboxes`, `/toggle-switches`, `/cards`, `/loaders`, `/inputs`, `/radio-buttons`, `/forms`, `/patterns`, `/tooltips`).
2. Filter UI on each listing page exposes: a tag pill row (e.g. `# neumorphism`, `# 3d`, `# gradient`), a **"All / Tailwind / CSS"** style toggle, a **Sort** dropdown (`Randomized | Favorites | Views | Recent`), a **theme** filter (`Any theme | Dark | Light`), and a **Category** dropdown.
3. Each card in the grid has a "Get code" button and a "Link to post" link.
4. Click into a component page (`/<username>/<friendly-id>` — e.g. `uiverse.io/cssbuttons-io/wonderful-baboon-62`) for the live preview and full code. The page embeds the post object with `html`, `css`, `prefixedCss` (scoped/vendor-prefixed), `scopedCss`, `theme`, `type`, `viewCount`, `isTailwind`, tags, and author info.
5. Copy the HTML and CSS blocks straight into your project.

No account is required to copy code (a "Join the Community" CTA is offered but optional, used for favoriting and submitting).

## MCP server
**None found.** No MCP server is shipped, documented, or linked from uiverse.io itself, its license/guidelines pages, or any "Resources" section in the footer (which lists only Cssbuttons.io, Neumorphism.io, Pixelrepo.com, Browsergames.gg, Azeron.ai, Tavernia.io). No mention of "MCP" or "Model Context Protocol" appears in any of the uiverse.io pages fetched. Search for a uiverse MCP server was not possible in this session (one external API call was denied), so this is "none found on the site itself" rather than an exhaustive ecosystem search.

## Category inventory
Captured from the live `postsByType` array embedded in the Remix loader state on uiverse.io pages (two snapshots verified — counts grow over time, so treat as a recent floor):

Snapshot A (page `/license`, captured 2025):
- Buttons — **2,544**
- Cards — **1,362**
- Loaders — **1,139**
- Switches (toggle switches) — **413**
- Inputs — **360**
- Checkboxes — **311**
- Patterns — **262**
- Forms — **243**
- Radio buttons — **185**
- Tooltips — **130**
- Notifications — **23**

Snapshot B (component page, late 2024) showed lower numbers across the board (buttons 2,028; cards 1,095; loaders 918; etc.) — confirming steady growth.

Nav order on the site is: **All · Buttons · Checkboxes · Toggle switches · Cards · Loaders · Inputs · Radio buttons · Forms · Patterns · Tooltips**. "Notifications" is not in the main nav but exists as a `type` in the backend. There is also a `/challenges` section (themed community contests), a `/spotlight` section, and `/blog`.

## 3 representative code snippets

All three are published under Uiverse's site-wide MIT license (see License section). Author attribution is preserved.

### 1) Button — `cssbuttons-io/wonderful-baboon-62` (gradient-border button)
Source: https://uiverse.io/cssbuttons-io/wonderful-baboon-62 · Author: cssbuttons-io · Type: button · Tailwind: no

```html
<button>
  <span class="text">Button</span>
</button>
```

```css
button {
  align-items: center;
  background-image: linear-gradient(144deg, #af40ff, #5b42f3 50%, #00ddeb);
  border: 0;
  border-radius: 8px;
  box-shadow: rgba(151, 65, 252, 0.2) 0 15px 30px -5px;
  box-sizing: border-box;
  color: #ffffff;
  display: flex;
  font-size: 18px;
  justify-content: center;
  line-height: 1em;
  max-width: 100%;
  min-width: 140px;
  padding: 3px;
  text-decoration: none;
  user-select: none;
  -webkit-user-select: none;
  touch-action: manipulation;
  white-space: nowrap;
  cursor: pointer;
  transition: all 0.3s;
}

button:active,
button:hover { outline: 0; }

button span {
  background-color: rgb(5, 6, 45);
  padding: 16px 24px;
  border-radius: 6px;
  width: 100%;
  height: 100%;
  transition: 300ms;
}

button:hover span { background: none; }
button:active { transform: scale(0.9); }
```

### 2) Loader — `alexruix/tame-fly-42` (bouncing ball + descending steps)
Source: https://uiverse.io/alexruix/tame-fly-42 · Author: alexruix · Type: loader · Tailwind: no

```html
<div class="loader"></div>
```

```css
.loader {
  position: relative;
  width: 120px;
  height: 90px;
  margin: 0 auto;
}

.loader:before {
  content: "";
  position: absolute;
  bottom: 30px;
  left: 50px;
  height: 30px;
  width: 30px;
  border-radius: 50%;
  background: #2a9d8f;
  animation: loading-bounce 0.5s ease-in-out infinite alternate;
}

.loader:after {
  content: "";
  position: absolute;
  right: 0;
  top: 0;
  height: 7px;
  width: 45px;
  border-radius: 4px;
  box-shadow: 0 5px 0 #f2f2f2, -35px 50px 0 #f2f2f2, -70px 95px 0 #f2f2f2;
  animation: loading-step 1s ease-in-out infinite;
}

@keyframes loading-bounce {
  0%   { transform: scale(1, 0.7); }
  40%  { transform: scale(0.8, 1.2); }
  60%  { transform: scale(1, 1); }
  100% { bottom: 140px; }
}

@keyframes loading-step {
  0% {
    box-shadow: 0 10px 0 rgba(0, 0, 0, 0),
                0 10px 0 #f2f2f2,
                -35px 50px 0 #f2f2f2,
                -70px 90px 0 #f2f2f2;
  }
  100% {
    box-shadow: 0 10px 0 #f2f2f2,
                -35px 50px 0 #f2f2f2,
                -70px 90px 0 #f2f2f2,
                -70px 90px 0 rgba(0, 0, 0, 0);
  }
}
```

### 3) Card — `MikeAndrewDesigner/fast-octopus-78` (animated gradient-wave profile card)
Source: https://uiverse.io/MikeAndrewDesigner/fast-octopus-78 · Author: MikeAndrewDesigner · Type: card · Tailwind: no

```html
<div class="e-card playing">
  <div class="image"></div>
  <div class="wave"></div>
  <div class="wave"></div>
  <div class="wave"></div>

  <div class="infotop">
    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" class="icon">
      <path fill="currentColor" d="M19.4133 4.89862L14.5863 2.17544C12.9911 1.27485 11.0089 1.27485 9.41368 2.17544L4.58674 4.89862C2.99153 5.7992 2 7.47596 2 9.2763V14.7235C2 16.5238 2.99153 18.2014 4.58674 19.1012L9.41368 21.8252C10.2079 22.2734 11.105 22.5 12.0046 22.5C12.6952 22.5 13.3874 22.3657 14.0349 22.0954C14.2204 22.018 14.4059 21.9273 14.5872 21.8252L19.4141 19.1012C19.9765 18.7831 20.4655 18.3728 20.8651 17.8825C21.597 16.9894 22 15.8671 22 14.7243V9.27713C22 7.47678 21.0085 5.7992 19.4133 4.89862ZM4.10784 14.7235V9.2763C4.10784 8.20928 4.6955 7.21559 5.64066 6.68166L10.4676 3.95848C10.9398 3.69152 11.4701 3.55804 11.9996 3.55804C12.5291 3.55804 13.0594 3.69152 13.5324 3.95848L18.3593 6.68166C19.3045 7.21476 19.8922 8.20928 19.8922 9.2763V9.75997C19.1426 9.60836 18.377 9.53091 17.6022 9.53091C14.7929 9.53091 12.1041 10.5501 10.0309 12.3999C8.36735 13.8847 7.21142 15.8012 6.68783 17.9081L5.63981 17.3165C4.69466 16.7834 4.10699 15.7897 4.10699 14.7235H4.10784ZM10.4676 20.0413L8.60933 18.9924C8.94996 17.0479 9.94402 15.2665 11.4515 13.921C13.1353 12.4181 15.3198 11.5908 17.6022 11.5908C18.3804 11.5908 19.1477 11.6864 19.8922 11.8742V14.7235C19.8922 15.2278 19.7589 15.7254 19.5119 16.1662C18.7615 15.3596 17.6806 14.8528 16.4783 14.8528C14.2136 14.8528 12.3781 16.6466 12.3781 18.8598C12.3781 19.3937 12.4861 19.9021 12.68 20.3676C11.9347 20.5316 11.1396 20.4203 10.4684 20.0413H10.4676Z"></path>
    </svg><br>
    UI / EX Designer<br>
    <div class="name">MikeAndrewDesigner</div>
  </div>
</div>
```

```css
.e-card {
  margin: 100px auto;
  background: transparent;
  box-shadow: 0px 8px 28px -9px rgba(0,0,0,0.45);
  position: relative;
  width: 240px;
  height: 330px;
  border-radius: 16px;
  overflow: hidden;
}

.wave {
  position: absolute;
  width: 540px;
  height: 700px;
  opacity: 0.6;
  left: 0;
  top: 0;
  margin-left: -50%;
  margin-top: -70%;
  background: linear-gradient(744deg, #af40ff, #5b42f3 60%, #00ddeb);
}

.icon { width: 3em; margin-top: -1em; padding-bottom: 1em; }

.infotop {
  text-align: center;
  font-size: 20px;
  position: absolute;
  top: 5.6em;
  left: 0; right: 0;
  color: rgb(255, 255, 255);
  font-weight: 600;
}

.name {
  font-size: 14px;
  font-weight: 100;
  position: relative;
  top: 1em;
  text-transform: lowercase;
}

.wave:nth-child(2), .wave:nth-child(3) { top: 210px; }

.playing .wave { border-radius: 40%; animation: wave 3000ms infinite linear; }
.wave          { border-radius: 40%; animation: wave 55s infinite linear; }
.playing .wave:nth-child(2) { animation-duration: 4000ms; }
.wave:nth-child(2)          { animation-duration: 50s; }
.playing .wave:nth-child(3) { animation-duration: 5000ms; }
.wave:nth-child(3)          { animation-duration: 45s; }

@keyframes wave {
  0%   { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
```

## Aesthetic notes
Because every snippet is community-submitted by a different author, the aesthetic floor and ceiling are both very wide — there is no enforced design language. The recurring trends visible across the most-populated categories and the homepage tag bar:

- **Neumorphism** — explicit homepage tag (`# neumorphism`); soft inset/outset shadows on light-grey surfaces. Uiverse's sibling site Neumorphism.io is even linked in the footer.
- **3D / pseudo-3D** — `# 3d` is a top tag. Lots of buttons with layered translateZ-style shadows, pressed-state Y-translates, "physical" depth.
- **Gradient & glow** — `# gradient` is a top tag. Conic/linear gradients on borders, animated background-position gradients, glowing box-shadows, neon edges (see snippet 1 and snippet 3 above — both lean hard on `linear-gradient(144deg, #af40ff, #5b42f3, #00ddeb)`-style palettes).
- **Glassmorphism** — frosted blur cards with `backdrop-filter`, semi-transparent strokes.
- **Retro / pixel / arcade** — recurring in cards and patterns categories.
- **Pure-CSS micro-animations** — checkboxes that morph, loaders that bounce/step (see snippet 2), toggles with smooth physics-y easing, hover effects that ripple, slide, or skew.
- **Patterns** category is essentially decorative CSS backgrounds (stripes, dots, isometric grids) — useful for hero sections.

Where Uiverse shines: high-effort, single-component "wow" CSS — things that would take 100+ lines to hand-roll. Where it's weak: composition (layouts, full pages), accessibility polish, and consistency across a chosen set.

## License & attribution
**MIT License**, site-wide for all UI elements. Verified verbatim from `https://uiverse.io/license`: *"MIT License — All content (UI elements) on this site are published under the MIT License."* This is also restated in the site footer on every page. MIT means you can use, modify, redistribute, and embed snippets in commercial work; you must preserve the copyright/permission notice when redistributing the code itself. There is no per-component license override visible — the license is global. No author-attribution UI requirement is stated, but keeping the author's username in a comment is good citizenship (MIT formally requires the notice be preserved with substantial copies).

## When to reach for Uiverse
Pick Uiverse over magicui / aceternity / shadcn when:

- You need **one specific, stand-alone "wow" element** (a glowing button, a wild loader, an animated card flourish) and you don't want React/Tailwind/Framer-Motion as a dependency.
- You're working in **plain HTML/CSS or a non-React stack** (Astro static, vanilla, Vue, Svelte, plain templates, email-ish previews) — Uiverse drops in cleanly because there's no JSX or hook contract.
- You're **prototyping fast** and want visual variety without designing every micro-element from scratch.
- You want a **pure-CSS animation** (no JS, no runtime) for performance or CSP reasons.
- You need a **pattern/background** for a hero or section divider.
- You're hunting a **single creative reference** to learn from (the code is short and readable).

Reach for something else when:

- You need a **coherent design system** across many components — Uiverse's variety becomes inconsistency at scale; pick shadcn/ui, Radix, or Aceternity.
- You need **accessible, keyboard-navigable, ARIA-correct** primitives (modals, comboboxes, menus) — Uiverse rarely guarantees this.
- You need **React/Next-native** components with props, state, and TS types — pick magicui, Aceternity, shadcn.
- You need **complex composed layouts** (dashboards, tables, navs with mobile drawer) — Uiverse is element-level, not layout-level.

## URLs
- https://uiverse.io/ (blocked by Cloudflare for the live agent fetch; content accessed via Wayback Machine snapshots below)
- https://web.archive.org/web/2024/https://uiverse.io/
- https://web.archive.org/web/2024/https://uiverse.io/elements
- https://web.archive.org/web/2024/https://uiverse.io/buttons
- https://web.archive.org/web/2024/https://uiverse.io/cards
- https://web.archive.org/web/2024/https://uiverse.io/license
- https://web.archive.org/web/2024/https://uiverse.io/guidelines
- https://web.archive.org/web/2024/https://uiverse.io/cssbuttons-io/wonderful-baboon-62
- https://web.archive.org/web/2024/https://uiverse.io/alexruix/tame-fly-42
- https://web.archive.org/web/2024/https://uiverse.io/MikeAndrewDesigner/fast-octopus-78
- https://web.archive.org/web/2024/https://uiverse.io/Nawsome/heavy-cheetah-95
- https://web.archive.org/web/2024/https://uiverse.io/adamgiebl/wise-moth-35
- https://web.archive.org/web/2024/https://uiverse.io/kennyotsu/fresh-lizard-20
- https://web.archive.org/web/2024/https://uiverse.io/elijahgummer/bright-chicken-11
- https://web.archive.org/web/2024/https://uiverse.io/Galahhad/breezy-wolverine-23
- https://web.archive.org/web/2024/https://uiverse.io/Codecite/angry-bullfrog-58
- https://web.archive.org/cdx/search/cdx?url=uiverse.io/elements*&limit=20&output=json&filter=statuscode:200

### Notes on data provenance
- Live uiverse.io returned Cloudflare "Attention Required" (403) to all curl + browser fetches from this environment, so all content above was extracted from Wayback Machine snapshots dated 2024-12-11 through 2025-01-14.
- Category counts come from `window.__remixContext.state.loaderData.root.postsByType` embedded in every uiverse.io page response (verified across multiple snapshots).
- Snippet HTML/CSS came from the same Remix loader state, fields `post.html` and `post.css` on each component page.
- License text comes from the rendered footer/legal section of `/license` and is repeated identically in the global site footer.
