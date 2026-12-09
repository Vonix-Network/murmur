---
name: vllm-serving-compat-shim
description: Use when a legacy route requests vLLM serving. Route to the canonical verified skill.
license: MIT
author: Hermes Agent
version: 2.0.0
category: mlops
---

<!-- provenance: hermes-oro:mlops/inference/serving-llms-vllm sha256:ab2e230951075410; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# vLLM serving compatibility alias

Load `vllm-serving` for the canonical workflow. Do not use this alias as a second independent runbook. It MUST NOT be loaded as a canonical workflow when `vllm-serving` is available.

## Boundary

The canonical skill owns version checks, flag validation, endpoint safety, functional gates, performance evidence, metrics, stop conditions, and production/effect boundaries. Sample commands are not proof of readiness.

## On-demand reference

| Need | Load |
|---|---|
| canonical workflow | `skill_view(name='vllm-serving')` |
