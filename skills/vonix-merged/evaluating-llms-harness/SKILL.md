---
name: evaluating-llms-harness
description: Use when benchmarking LLMs with lm-evaluation-harness. Produce reproducible results.
license: MIT
author: Hermes Agent
version: 2.0.0
category: mlops
---

<!-- provenance: hermes-oro:mlops/evaluation/lm-evaluation-harness sha256:3403c9ba4db3a4e9; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# LLM evaluation harness

## Use this skill when

Use this skill when evaluating, comparing, regression-testing, or reporting language-model quality with `lm_eval`.

## Core rules

- Check live `lm_eval --help`, installed version, task registry, model backend, and tokenizer support before running.
- Pin model ID/revision or checkpoint digest, tokenizer, task names/version, prompt template, few-shot count, batch/device settings, package versions, seed, and output path.
- Do not compare results from different task versions, prompts, few-shot settings, or scoring rules as if they were the same experiment.
- Treat benchmark numbers as experiment evidence, not proof of general intelligence, production readiness, safety, or user satisfaction.
- Do not include private evaluation data or credentials in logs or reports.

## Workflow

1. **Inspect.** Record versions, hardware, model/tokenizer identity, backend, and available task names. **Done when** the environment is reproducible.
2. **Define the suite.** Select tasks, splits, few-shot policy, generation settings, and metrics. **Done when** the experiment specification is written.
3. **Run a smoke test.** Execute one small task/sample with the final command shape. **Done when** the backend loads and the output schema is valid.
4. **Run the pinned evaluation.** Write results and samples to a unique path. **Done when** the process exits and the artifact exists.
5. **Validate results.** Read back metadata, task counts, scores, errors, skipped items, and resource usage. **Done when** no silent skip or partial run is mistaken for a complete result.
6. **Compare or report.** Compare only compatible experiments; report uncertainty, failures, and environment differences. **Done when** every score has a provenance record.

## Stop conditions

Stop if model/revision, tokenizer, task version, scoring, prompt, environment, or result completeness is unknown. Stop if the run silently skips tasks, produces malformed output, or uses unauthorized/private data.

## Verification checklist

- [ ] live CLI/package/task registry checked;
- [ ] model, tokenizer, task, prompt, and environment pinned;
- [ ] smoke test passed;
- [ ] complete result artifacts read back;
- [ ] skipped/error items reported;
- [ ] comparisons use compatible experiments;
- [ ] benchmark claims are not overstated.

## On-demand references

| Need | Load |
|---|---|
| backend commands and task branches | `skill_view(name='evaluating-llms-harness', file_path='references/benchmark-guide.md')` |
| reproducible comparison/report schema | `skill_view(name='evaluating-llms-harness', file_path='references/api-evaluation.md')` |
