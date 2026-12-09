# Visual-Appeal Audit Recipe

When the user asks "would you do anything to make this website feel more appealing?" or similar, run this loop instead of an ad-hoc opinion dump. This is the workflow that landed three reversible commits on vonix.network in one session with vision-verified results.

Distinct from a **structural audit** (find broken / inconsistent / duplicated code). This is the **first-impression audit**: would a target user want to stay, click, share? Different lens, different recommendations.

---

## Phase 1 — collect ground truth (don't theorize)

1. **Navigate to each major page** in a real browser. `browser_navigate` to `/`, `/<primary-product>`, `/<secondary-product>`, `/about`, `/<api-or-docs>`. Don't audit from memory or from the repo — render the live page.

2. **Per page, run a vision pass with HARSH framing.** The prompt that gets useful output:
   > "I'm doing a visual APPEAL audit (not structural). Be honest, no praise padding. Rate from a [target-audience] perspective: (1) emotional pull / vibe, (2) [specific element], (3) [specific element], …, (N) what's MISSING that would make this feel like [the thing it's selling]. Be specific. I want criticism."
   - Frame yourself as the target audience ("a Minecraft player from r/admincraft", "a finance lead skimming a vendor page", "a teen on TikTok mobile").
   - Number the things you want rated so the model addresses each.
   - End with "what would 10x this page's pull?" — that's where the best single recommendation comes from.

3. **Capture verbatim what the vision model says.** Don't summarize. The model's exact phrasing ("competent dark-mode SaaS cosplaying as a gaming network", "digital empty restaurant at 8pm") becomes the diagnostic language for the report. It also lets the user feel the gap rather than read a sanitized version of it.

4. **Specifically inspect the loading and empty states.** Page 1 of a vision audit usually catches the populated, post-load state. The brutal flaws hide in:
   - Stat bands during the loading window (`0 PLAYERS ONLINE / 0/6 SERVERS UP` painted while data resolves — see pitfall #9)
   - Per-row em-dashes during pings (`— PLAYERS / — SLOTS / — PING`)
   - Empty leaderboards / feeds / lists (the `<p>No entries yet</p>` antipattern — see pitfall #11)
   - Broken `<img>` slots with `onerror="this.remove()"` inline handlers (CSP-unfriendly AND prove the asset never shipped)

   If those aren't in the first vision snapshot, navigate again with cache-bust query and ask the model specifically about the loading window.

---

## Phase 2 — synthesize, score, rank

Write a single audit report to `/tmp/<site>-visual-appeal-audit.md`. Required sections:

- **Headline finding** — one paragraph naming the dominant gap. ("Looks clean but reads as dead." "Sells X with zero humans on the page." "Hero is a category error — selling [X] but visualizing [Y]." )
- **Per-page gut scores** — one-line diagnoses, `/10`. Calibrates the user on which pages need work.
- **Top 10 ranked upgrades** with ROI columns: **Impact** × **Effort** (S/M/L) + a one-line "why this matters." First three should be the highest-ROI wins.
- **Each upgrade maps to a specific component** from this skill's references (Magic UI `BorderBeam`, Aceternity `CardSpotlight`, ReactBits `Aurora`, etc.) — never "add some animation" or "make it pop."
- **What this site does NOT need** — explicit anti-recommendations. "Don't add Meteors/Sparkles/FloatingDock — they'd fight the existing motion vocabulary." This is where you stop the user from over-building.
- **One-paragraph executive summary** at the end — the version the user will actually quote back to themselves.
- **File-by-file change checklist** — the table the next session uses to start work. Each row: `file path | change | skill reference`.

---

## Phase 3 — implement in committed stages (operator preference)

The user wants **one commit per logical stage**, not one fat commit. Encoded in the parent SKILL.md "Multi-stage UI refactor on a live site" workflow section. Recipe in short:

0. **`git status --short` first.** If there's uncommitted WIP not from this session, snapshot it as its own baseline commit BEFORE touching anything (`chore: snapshot pre-audit WIP for rollback baseline`). Future stages branch from clean.
1. **Pick the lowest-risk highest-ROI items first.** From the vonix session: stage A = kill the zero-state lie (pure refactor, no design change); stage B = warm accent token (3 rules, restrained); stage C = aspirational empty state (single component, isolated blast radius). Each touches < 5 files.
2. **Build + visual-verify between commits**. `npx astro build` (or equivalent), redeploy or `chmod -R a+rX dist`, `browser_navigate` to the affected page, `browser_console` to read computed styles, `browser_vision` to compare against the audit's diagnosis.
3. **Each commit message includes:**
   - Audit finding number it addresses
   - Files changed and the architectural reasoning (not the diff — git already has that)
   - Rollback instruction: `git reset --hard <prev-sha>` returns to <named-prior-stage>
   - Live-verification note ("Verified at https://example.com/page: X")
4. **Final reply lists the full chain with shas.** User can revert any stage independently or wipe all your work with one command.

---

## Phase 4 — verify empty / loading / error states with DOM injection

Production has live data, but your fix is for empty states. Verify them anyway:

1. Build + deploy.
2. `browser_navigate` to the page that has the affected branch.
3. `browser_console` to:
   - Read computed styles (`getComputedStyle(...).backgroundColor` etc) — confirms your token wiring actually applied.
   - Inject the empty-state markup into the DOM with the correct Svelte-scoped / framework-scoped class names (copy from sibling rendered elements). Set `opacity:1` inline so staggered-in elements don't disappear before the screenshot.
   - Disable any polling/interval that would re-render and clobber the injection (or use a MutationObserver to re-inject).
4. `browser_vision` with a prompt that NAMES every element the model should look for. Don't ask "rate this card" without describing what should be in it — vision will fabricate a critique of whatever it sees and you'll burn time reconciling.
5. If the vision model says "I don't see the artifact," it's correct — the injection got clobbered or scoped-styles didn't apply. Fix the injection; don't push back.

This is how stage C's leaderboard empty card got verified despite the live API returning 5 real rows.

---

## Phase 5 — final reply pattern

End the session with:
- Two-section structure: **"what just shipped"** + **"what's next from the top-10."**
- Every shipped change tied back to its audit finding number.
- The rollback chain stated explicitly (sha + name + scope).
- Next-pick recommendation with reasoning, in case the user says "proceed" again.

Don't ship + stay silent. Don't ship + dump diffs. Ship + summarize + offer next stage.

---

## Gotchas this recipe specifically dodges

- **Vision model rating the populated state instead of the empty state** → use DOM injection (Phase 4).
- **Building the perfect long-form audit report instead of shipping a single commit** → Phase 3 forces incremental commits with stage-named shas.
- **Reflexive `git add -A` staging the project's `.bak.*` cruft** → pitfall #8, check `git status --short` before every commit.
- **Recommending Magic UI / Aceternity components that fight the site's existing motion vocabulary** → audit's "anti-recommendation" section forces you to name what NOT to add.
- **Marketing counters that ship `0%` in SSR HTML and animate up** → pitfall #9, eager-SSR by default.
- **Recommending shader backgrounds for every page** when the site already has one expensive shader → per-page shader discipline (per the vonix audit: Lightfall stays on `/` and `/network`, lighter Aurora/Spotlight on copy-heavy pages).

---

## Phrases that got useful vision pulls (steal these)

- "Honest, harsh critique — no praise padding."
- "What's MISSING that would make this feel like [thing-it-claims-to-be]?"
- "Does this look like [target-vibe] or like a generic dark-mode SaaS template?"
- "Three stacked 'this is broken' signals" — for diagnosing zero/em-dash/empty co-occurrence.
- "Digital empty restaurant at 8pm" — for empty-state diagnoses.
- "Reads like a land grab" — vision's own phrase for a well-executed aspirational empty state. Use as a goal-state for your empty-state designs.
