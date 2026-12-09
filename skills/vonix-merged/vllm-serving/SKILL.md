---
name: vllm-serving
description: Use when serving LLMs with vLLM. Configure, test, and verify an endpoint safely.
license: MIT
author: Hermes Agent
version: 2.0.0
category: mlops
---

<!-- provenance: hermes-oro:mlops/inference/vllm-serving sha256:c03b801cfabc2c74; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# vLLM serving

## Use this skill when

Use this skill when installing, configuring, benchmarking, debugging, or operating a vLLM inference server or its OpenAI-compatible API.

## Do not use it for

Do not treat sample commands, a running process, or a green local benchmark as production readiness. Deployment, public exposure, traffic cutover, credential changes, and GPU-host mutation require their own authority and verification route.

## Core rules

- Check the installed vLLM version and live `vllm serve --help` before using flags. Version drift invalidates remembered flags.
- Pin model ID, model revision, tokenizer, quantization, tensor-parallel size, GPU count, maximum context, port, host binding, and intended traffic class.
- Use `host=127.0.0.1` for local-only tests. Do not bind `0.0.0.0` unless public exposure is explicitly authorized and protected.
- Use `/health`, `/v1/models`, a representative request, and metrics read-back as separate gates.
- Measure time-to-first-token, tokens/second, error rate, concurrency, memory headroom, and context-limit behavior. Do not invent thresholds; record the owner or product target.

## Workflow

1. **Inspect environment.** Record OS/GPU/driver/CUDA, Python environment, vLLM version, model location, and available disk/VRAM without exposing credentials. **Done when** the toolchain and capacity are known.
2. **Select configuration.** Choose offline inference, local API, or production candidate; choose quantization and tensor parallelism only from live support. **Done when** every selected flag is verified by help or docs.
3. **Start a disposable candidate.** Use a unique port/log path and local binding. **Done when** the process starts and the log contains a real readiness signal.
4. **Run functional gates.** Check health, model listing, a representative request, invalid input, context limit, and shutdown behavior. **Done when** each result is recorded.
5. **Run performance gates.** Use a bounded load test. Record concurrency, prompt/output sizes, TTFT, throughput, errors, and peak memory. **Done when** results are compared to the pinned target.
6. **Inspect observability.** Read `/metrics` on the actual configured endpoint and verify required metrics are present. **Done when** the monitoring path is proven.
7. **Report disposition.** Return `candidate`, `blocked`, `rejected`, or `operator_action_required`; list exact command results, artifact/log paths, and unresolved external effects. **Done when** no production/acceptance claim relies only on process status.

## Stop conditions

Stop if the model/revision, GPU capacity, version support, endpoint authority, benchmark target, or production exposure is ambiguous. Stop on OOM, readiness failure, unexpected network binding, secret exposure, or a failed negative test.

## Verification checklist

- [ ] live version and flags were checked;
- [ ] model/revision and configuration are pinned;
- [ ] endpoint is bound only as authorized;
- [ ] health, model, request, negative, and shutdown gates ran;
- [ ] metrics and bounded performance evidence were read back;
- [ ] candidate status is separate from production readiness and effect authority.

## On-demand references

| Need | Load |
|---|---|
| complete vLLM commands and tuning branches | `skill_view(name='vllm-serving', file_path='references/full-vllm-runbook.md')` |
| quantization/GPU compatibility | `skill_view(name='vllm-serving', file_path='references/compatibility-matrix.md')` |
