---
name: delegation-prompt-engineering
description: Write delegation briefs, worker contracts, uncertainty protocols, escalation handoffs, reviewer prompts for Hermes children or CLI workers. Use when dispatching/resuming an agent; pair with hermes-model-routing for model choice and evidence-gated-agent-orchestration for acceptance.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/delegation-prompt-engineering sha256:77295ee15ab4beaa; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Delegation Prompt Engineering

> **Compatibility shim:** the canonical common delegation contract lives in `agent-delegation`. Use this name only for legacy prompt-engineering requests. This shim owns no packet contract.

## Overview

Load `agent-delegation` for the shared contract and use its exact packet reference: `skill_view(name='agent-delegation', file_path='references/contracts/packet-contracts.md')`. Keep `evidence-gated-agent-orchestration` and `hermes-model-routing` as the separate authorities for acceptance and routing.

## Legacy name behavior

Use this name only when a caller explicitly requests legacy prompt-engineering semantics. Otherwise load `agent-delegation` first and then the selected branch reference; this shim must not compete with the umbrella.
## Legacy runbooks

The historical full body is preserved at `references/legacy-full-skill-20260806.md` for unusual prompt/reviewer recovery. Ordinary dispatch uses `agent-delegation`; do not load this compatibility body as a second common contract.
