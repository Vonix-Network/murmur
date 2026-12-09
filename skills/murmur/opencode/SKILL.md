---
name: opencode
description: Delegate coding to OpenCode CLI (features, PR review).
license: MIT
author: Hermes Agent
version: 1.3.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/opencode sha256:3d6cfe696db26982; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# OpenCode — compatibility shim

## When to Use

Use when the user explicitly selects OpenCode or the approved workflow calls for it. Load `agent-delegation` first, then `agent-delegation/references/cli/opencode.md` for provider-specific installation, TUI, and CLI behavior; do not load the legacy generic shims for ordinary dispatch.

## Readiness and free-route verification

Use this sequence before claiming OpenCode or a free model route is available:

1. Resolve the actual binary before installing anything:
   ```bash
   command -v opencode || true
   command -v -a opencode 2>/dev/null || true
   test -x "$HOME/.opencode/bin/opencode" && "$HOME/.opencode/bin/opencode" --version
   npm view opencode-ai version --json  # discovery only; do not replace a working native binary blindly
   ```
   If a working binary exists outside `PATH`, prefer a reversible symlink into an existing user `PATH` directory over an unnecessary reinstall; verify `command -v opencode` and `opencode --version` afterward.

2. Read authentication state without exporting credentials:
   ```bash
   opencode auth list
   ```
   `No authenticated integrations` is useful route evidence when a built-in free route is expected, but never print `auth export` or credential-bearing files.

3. Confirm the exact model ID in the live OpenCode catalog:
   ```bash
   opencode models | grep -Fx 'opencode/deepseek-v4.1-flash-free'
   ```
   A catalog entry proves availability in the client catalog, not entitlement or successful inference.

4. Run a bounded smoke in a disposable scratch directory, not a project tree:
   ```bash
   mkdir -p "$TMPDIR/opencode-smoke"
   opencode run --model opencode/deepseek-v4.1-flash-free --format json \
     'Reply with exactly OPENCODE_DEEPSEEK_FREE_SMOKE_OK and nothing else. Do not use tools or modify files.'
   ```
   Require exit code 0, the exact marker, and a non-error completion. Do not use a coding task as the first route probe because tool activity can obscure a transport or entitlement failure.

5. Verify the resolved model and cost from the exported session, not from the command argument alone:
   ```bash
   opencode session export <session-id> > "$TMPDIR/opencode-smoke/session.json"
   ```
   Confirm `model.providerID == "opencode"`, `model.id == "deepseek-v4.1-flash-free"`, and `cost == 0`. The launcher pin is not proof if the session metadata disagrees.

6. Report the boundary precisely: this proves a current no-auth free bounded completion. It does not prove unlimited quota, privacy suitability, production reliability, or full coding-agent tool behavior. Keep free third-party routes on public/synthetic data until privacy, retention, tool-call, and task-shaped gates pass.

### Free DeepSeek agent rule

For OpenCode's built-in route, use the exact ID `opencode/deepseek-v4.1-flash-free`; do not substitute OpenRouter, Token Harbor, or another gateway's model ID. When an external gateway is selected, verify its own catalog, API shape, terms, and exact completion separately because OpenAI compatibility does not transfer entitlement or privacy guarantees.

## Boundaries

`agent-delegation` owns the common packet, lifecycle, cache, candidate-only, and parent-verification contract. `evidence-gated-agent-orchestration` owns risk/acceptance; `hermes-model-routing` owns route/model selection. Verify the real CLI, workspace, diff, and gates independently; do not treat OpenCode self-report as acceptance.

## On-demand legacy detail

The prior full runbook is preserved at `references/legacy-full-skill-20260806.md` for unusual installation, TUI, or recovery cases. Do not load it for ordinary dispatch.
