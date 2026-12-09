# Codex default-route parity and review closure

Use when an owner says a fresh interactive `codex` session works but an automated review attempt fails.

## Known-good sequence

1. Start a fresh session and run `codex`; for automation, use `codex exec` with no provider override first.
2. Record `codex --version`, live `codex exec --help`, and the startup banner's model, provider, sandbox, and reasoning effort.
3. For the verified Routera Terra path, use:

```bash
codex exec \
  -m openai/gpt-5.6-terra \
  -c model_reasoning_effort=xhigh \
  -s read-only \
  --skip-git-repo-check \
  --ephemeral \
  -C /absolute/candidate \
  -o /absolute/verdict.json \
  - < /absolute/review-brief.md > /absolute/review.log 2>&1
```

4. Put the full JSON contract in the prompt. Use one unique `-o` output file and validate it parent-side.
5. Do not add `--output-schema` to the substantive request until a same-route probe proves that schema enforcement works.
6. Compare client version, provider selection, model ID, sandbox, output flags, schema mode, and prompt size before attributing a provider error to balance or entitlement.

## Evidence boundary

The exact route and verdict file must be read back. A marker, process exit, banner, or transcript summary is not acceptance. Runtime checks not performed by the verifier remain unavailable. Hermes acceptance and owner effect authority remain separate.

## Historical verified observation

On 2026-08-26, Codex `0.149.1` with the configured default provider `routera` produced an independent Terra `ACCEPT` for the VonixGuardian 1.4.3 candidate. Earlier `0.144.5` attempts using a different invocation shape failed before producing a verdict. Treat the version as an observed variable and re-check it on every route investigation; do not hardcode it as a permanent requirement.
