---
name: computer-use-compat-shim
description: Use when a legacy route requests computer-use. Route to the canonical verified skill.
license: MIT
author: Hermes Agent
version: 2.1.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/computer-use sha256:70c1a58d943941c6; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Computer-use compatibility shim

Load the canonical `computer-use` skill for the workflow. This file exists only for legacy route compatibility and is not a second authority. It MUST NOT be loaded as a canonical workflow when the canonical entry is available.

## Boundary

The canonical skill owns capture-first behavior, semantic targeting, background delivery, structured effect handling, typed browser binding, escalation, secret safety, protected-dialog handling, and final read-back.

## On-demand reference

| Need | Load |
|---|---|
| canonical workflow | `skill_view(name='computer-use')` |
