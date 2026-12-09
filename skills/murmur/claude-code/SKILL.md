---
name: claude-code
description: Delegate coding to Claude Code CLI (features, PRs).
license: MIT
author: Hermes Agent + Teknium
version: 2.3.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/claude-code sha256:81ec36573839a00e; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Claude Code — compatibility shim

## When to Use

Use when Claude Code is the actual selected CLI for UI/frontend work, refactoring, or UI-heavy review. Load `agent-delegation` first, then `agent-delegation/references/cli/claude-code.md` for the compact provider path; do not load the legacy generic shims for ordinary dispatch.

## Boundaries

The common packet, lifecycle, cache, candidate-only, and parent-verification rules live in `agent-delegation`. Risk/acceptance stays in `evidence-gated-agent-orchestration`; route and role choice stays in `hermes-model-routing`.

Never put credential values in prompts or logs. Verify the real CLI help, auth route, workspace, diff, and gates independently. Claude Code output is a candidate, never acceptance or effect authority.

## On-demand legacy detail

The prior full runbook is preserved at `references/legacy-full-skill-20260806.md` for unusual recovery or provider-specific cases. Do not load it for ordinary dispatch.
