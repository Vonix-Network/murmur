---
name: discord-status-cards
description: Format Discord status/control-plane cards; use for pass/fail reports and readable multiline entries.
license: MIT
author: Oro / Vonix
version: 1.2.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/discord-status-cards sha256:29beeab43393424d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Discord Status Cards

Use when dense build, gate, verifier, readiness, health, or control-plane status needs a concise human Discord card.

## Hard contract

1. State what happened, human outcome, blocker/why, and next action in that order.
2. Green means independently verified acceptance/health. Exit 0, worker completion, or self-report alone is not green.
3. Keep technical IDs, short pins, and branch names secondary; never expose secrets, raw env, or sensitive traces. When reporting a build or repair to Venix, show the work in one consolidated update: name the changed files and behavior, exact commit and branch, and whether the ref was read back remotely or is still local. Give the gate's before/after counts on the same cases, the decisive control, and a readable evidence path or attachment. Label any corrected harness, partial result, or unrun gate instead of presenting a bare verdict.
4. Any logical multiline entry that benefits from alignment/copying—paths, skills, files, artifacts, IDs, commands, or similar—gets one fenced `text` block with heading/prose outside. Never fragment it into one inline code span per line.
5. Current-thread Oro replies use hybrid prose + `EMBED:/path.json` when the live plugin is verified. Official Vonix announcements use the official API route. Otherwise use markdown fallback.

## Typical triggers

- worker/build completion or candidate-only result;
- acceptance, independent-verifier, risk-gate, deploy-readiness, cron, or health status;
- owner says a machine dump is hard to read in Discord.

Do not use for player announcements, moderation, marketing, or long prose.

## Outcome vocabulary

- verified accepted/healthy: `#2ECC71`
- candidate/needs review: `#F1C40F`
- blocked/rejected/hard failure: `#E74C3C`
- in progress/info: `#3498DB`
- owner effect authority needed: `#E67E22`
- neutral/no verdict: `#7C3AED`

Never invent acceptance. A same-digest verifier skip is not automatically a hard failure; state the evidence and pending decision.

## Lazy references

Load only the branch required:

- `references/card-contract.md` — schema, human language mapping, field limits, outcome examples, and multiline formatting.
- `references/delivery-and-formatter.md` — formatter commands, `EMBED:` path rules, surface matrix, plugin identity, fallback, and read-back requirements.
- `references/outcome-colors.md` — detailed color rules and exit-code traps.
- `templates/grokbuild-completion.status.json` — structured status input.
- `scripts/format_status_card.py` — deterministic JSON → embed/markdown formatter.

## Boundary

This skill owns card content, truthful outcome semantics, and readability. `discord-hybrid-embed-delivery` owns transport/plugin mechanics; `discord-rich-messaging` owns general reply composition; `venary-admin-api` owns official authenticated channel writes.

## Verification

Before claiming success, validate Discord bounds, secret safety, outcome/color truth, selected delivery surface, and the surface-specific render/read-back evidence. A formatter exit code or POST success alone is insufficient.
