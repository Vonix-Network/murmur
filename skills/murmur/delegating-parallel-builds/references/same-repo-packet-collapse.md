# Wave-plan collapse — when parallel packets share a repo

This reference captures a class of pre-dispatch design mistake that surfaces
whenever a "big multi-surface rebrand / feature landing" splits into more
packets than the codebase's actual parallelism budget can absorb.

## The trap

You draft a 5-packet W3 fanout that looks disjoint on the file map:
- Packet A owns `src/pages/index.astro`, `src/components/hero/**`, `src/styles/**`, `src/layouts/**`.
- Packet B owns `src/pages/pricing.astro`, `src/pages/models.astro`, `src/pages/docs/**`, `src/content/**`.
- (Plus C/D/E in different repos or dirs — those are truly disjoint.)

A and B look independent: no file collision, non-overlapping subdirectories.
So you fan out both.

They are NOT actually independent, and this bites you:

1. **They share `package.json` / `astro.config.mjs` / `tsconfig.json`.** Only
   one subagent can safely add dependencies or integrations; the other's
   `npm install` blows away the first's if timing is unlucky.
2. **They share the layout / token / component contract.** Packet B needs
   Packet A's `BaseLayout.astro` and `tokens.css` before it can render
   consistently — so B either waits (defeats parallelism), duplicates the
   scaffold (integration merge conflict), or ships pages that don't
   inherit the correct chrome (audit later flags "pricing page has default
   Astro styles, doesn't match landing").
3. **`git init` and the first commit only make sense once.** If A commits
   the scaffold and B tries to commit content on top, either B's parent
   commit is A's (serial) or B force-inits (destroys A's history).
4. **Any framework-level knob** — Tailwind theme, MDX integration, base
   URL, output mode — is a globally shared surface, not a file. Two agents
   editing "different files" in the same repo will still fight for that
   knob.

## The rule

**Collapse same-repo packets into a single owner even when they own
different sub-paths.** The parallelism unit is the *repository*, not the
directory. If two packets share:

- `package.json`, `pnpm-lock.yaml`, `Cargo.toml`, `pyproject.toml`
- root-level framework config (`astro.config`, `next.config`, `vite.config`, `tsconfig`)
- shared design tokens / global CSS / a `BaseLayout` component
- the same `git init`'d history

they should be ONE packet, executed serially by ONE subagent. Give that
subagent a fatter, better-ordered goal (scaffold → tokens → layouts →
landing → additional pages → build → commit) instead of splitting.

## The math

5-packet W3 with two same-repo packets = 5 dispatches, ~4 real parallelism
units, and a guaranteed integration merge step where the parent stitches
the two same-repo commits. **The coordination cost eats the parallelism
win.** Expected outcome: A finishes, B finishes 30–60 seconds later with a
scaffold conflict, parent spends 5 minutes reconciling — total wall-clock
worse than a single 90-second sequential packet.

4-packet W3 with the same-repo packets collapsed = 4 dispatches, 4 real
parallelism units, no integration merge. Cleaner and faster.

## The check before dispatch

For each proposed packet pair (P_i, P_j), ask:
1. Do they cd into the same repo root?
2. Do they modify (or need to read) any of the same "framework knob" files
   listed above?
3. Does one need artifacts the other creates (a layout, a token file, a
   config integration)?

If yes to any of them, **merge P_i and P_j into a single sequential packet
owned by ONE subagent**. Adjust the packet goal to sequence the work
internally.

## Real session

Pheonix Router rebrand W3 was originally drafted 5-packet:
- A: Astro scaffold + hero + tokens + layouts
- B: Astro pricing/models/docs/changelog pages
- C: React SPA rebrand
- D: nginx vhost
- E: brand assets (parent-local)

Collapsed to 3 real dispatches:
- A+B → single Astro subagent, full scaffold + all pages in one goal, sequenced internally
- C → React subagent (different repo)
- D → nginx subagent (different repo)
- E → parent-local (image gen tool not on subagent toolsets)

Same coverage, half the coordination surface, no integration merge step.
