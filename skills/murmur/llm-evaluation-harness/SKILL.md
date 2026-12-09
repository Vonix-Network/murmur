---
name: llm-evaluation-harness
description: Use when benchmarking LLMs with lm-evaluation-harness. Route to the canonical runbook.
license: MIT
author: Hermes Agent
version: 2.0.0
category: mlops
---

<!-- provenance: hermes-oro:mlops/evaluation/evaluating-llms-harness sha256:582281a1a2e844b5; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# LLM evaluation compatibility alias

Load `evaluating-llms-harness` for the canonical workflow. This alias has a distinct name so the active catalog has no duplicate identifier. It MUST NOT be loaded as a second canonical runbook.

## Boundary

The canonical skill owns experiment pinning, live CLI checks, smoke tests, result completeness, reproducibility, and claim limits.
