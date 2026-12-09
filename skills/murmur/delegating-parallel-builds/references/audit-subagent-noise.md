# Audit-subagent third-party reports are unreliable in three specific ways

Pitfall #17 companion. The read-only "final audit" subagent that runs at the end of a fan-out wave (per the fan-out + adversarial pattern) does NOT lie about its own work — it doesn't produce artifacts. But it routinely mis-reports the **artifacts other subagents produced** in three specific ways. Parent must verify each claim against ground truth before acting on the report.

## The three failure modes

**1. Cache staleness.** Audit subagent hits a URL that returns stale content (CDN cache, browser cache, `dist/` written but nginx served an older copy for 60s, `curl` before build finished replicating). It reads the stale content, reports on it, and by the time the parent reads the report, ground truth has changed. Similar to `#7b` (subagent verification is true at the moment they run it, not now) but for the *audit* variant — the auditor never had ground truth in view.

**2. Missing whitelist context.** Audit subagent greps for "not-brand" or "not-expected" patterns without a list of what's LEGITIMATELY not-brand (semantic tokens, third-party library colors, deliberate exceptions). Every legitimate exception looks like a bug.

**3. Vision-model / OCR / static-analysis noise carried into the report.** The audit subagent used a vision or lint tool that produced a "helpful suggestion" (spelling correction, "should this be typed?", "unused import"), and the audit surfaces the suggestion as a finding without domain-checking it.

## Real session — Pheonix Router rebrand, July 2026

Wave-4 audit subagent produced a verdict of "SHIP WITH FOLLOW-UPS" with three specific claims — all of which turned out to be wrong when the parent verified:

1. **"Streaming demo packet never committed — hero is a static block."** — WRONG. `ls src/components/islands/StreamDemo.svelte` = present. `grep StreamDemo src/pages/index.astro` = mounted. `curl -s https://phoenix.vonix.network/ | grep astro-island` = 2 hits with StreamDemo hydration tag. The audit subagent had read stale browser cache (or a `dist/` that was a build behind) and reported the absence of a file that was live in prod at the time it wrote the report.

2. **"Six residual non-amethyst hexes remain: `#34d399 #53eafd #00d2ef #00bb7f #00d294 #ec6cff`."** — SEMI-WRONG. `#34d399` (Tailwind emerald-400) is the codebase's `--color-success` semantic token — a legitimate success-state color, NOT brand palette bleed. Same for the other four — they're chart-series colors, level-up toast, semantic status greens. The audit subagent grepped for "non-amethyst hexes" without a whitelist of legitimate semantic colors, and reported them all as leaks. Acting on the report would have meant replacing green success indicators with purple — a real regression.

3. **"Fix the misspelling: Pheonix should be Phoenix (HN will notice)."** — WRONG. Intentional brand misspelling confirmed by user twice this session. The vision model tried to "helpfully" correct it, and the audit subagent surfaced the vision's suggestion as a bug. Acting on it would have unshipped the brand identity the user explicitly chose.

## The fix — verify every audit-report claim before acting

1. **File-exists claims → `ls` / `stat` the file yourself.** "Never committed" reports are the highest-value verification target because they trigger the most expensive follow-up work.
2. **"Deployed/served" claims → `curl` the live URL with a cache-buster.** `?cb=$(date +%s)` in the URL forces the CDN to fetch. If the audit ran against a stale cache, the fresh `curl` will show what's actually live now.
3. **"Bug found" claims → domain-check before fixing.** For each finding: is it in a semantic-color allowlist? Is it in a "known intentional exception" list from the brief / plan? Is it a pattern the user has previously confirmed as correct? If yes to any → not a bug, note as `WONTFIX (intentional)` in the wave plan and skip.
4. **Vision-model suggestions carried in the report → treat as WEAK signal, not finding.** Especially for brand strings, intentional stylistic choices, and anything the user has approved. Vision loves to "correct" intentional design decisions — brand misspellings, unusual colors, minimalist layouts.

## Dispatch-time prevention

The audit subagent's `context` MUST include (this is the fix that would have prevented all three misses in the real session):

- **The intentional-exceptions list.** e.g. "Amber = LIVE-signal only, but 2 amber elements are legitimate: the hero LIVE pill AND the streaming demo LIVE dot."
- **The semantic-color allowlist.** e.g. "`#34d399` = success, `#f43f5e` = danger, `#fbbf24` = warm/LIVE — these are semantic tokens, NOT brand palette leaks. Do NOT flag them."
- **The brand-string exceptions.** e.g. "`Pheonix` is intentional misspelling — confirmed by user. Flag ONLY `Phoenix` as a bug."
- **A cache-busting instruction.** e.g. "Add `?cb=$(date +%s)` to every URL you audit — do not trust the CDN cache to be fresh."

Without these, the audit subagent produces confident-sounding reports that require parent-thread verification before acting. WITH these, the reports become directly actionable.

## Smell test before acting on an audit report finding

"Is this claim about (a) a file existing, (b) a URL returning content, or (c) a pattern being wrong?"

If yes to any, run the verification command yourself before dispatching a fix. Cost: 10-30 seconds per finding. Value: not undoing shipped work based on a stale-cache read.

## Related pitfalls

- `#4c` — subagent's own `cargo check` claim is stale by the time the parent reads it. Same shape, different subject (self vs. sibling artifacts).
- `#7b` — subagent verification is "true in their local timeline, not true now" after sibling writes. Parent verification is mandatory. Audit-subagent variant is: their claim about *sibling* work is true in whatever cache they saw, not true now — same rule.
- `#15` — subagent test-pass/fail self-reports are unreliable. Re-run on parent thread. The audit-subagent extension is: THIRD-PARTY test-pass/fail claims are equally unreliable when they're about sibling work.
