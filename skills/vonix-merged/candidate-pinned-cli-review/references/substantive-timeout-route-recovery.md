# Substantive verifier timeout and same-model route recovery

Use this reference when an independent read-only CLI review passes a tiny route probe but does not produce a complete durable verdict before its wall-clock bound.

## Meaning of exit `124`

When a command is wrapped as:

```sh
timeout <seconds> codex exec ...
```

GNU `timeout` returns exit `124` when the wall-clock limit is reached. It is an operational completion signal from the wrapper, not a candidate verdict. It does not by itself prove a code defect, test failure, provider balance exhaustion, or model rejection.

The required interpretation is:

```text
substantive review incomplete
verdict unavailable unless complete JSON is recoverable
acceptance fails closed
```

Preserve the transcript and output paths. Search for one complete JSON object that matches the exact candidate ID, pin digest, manifest digest, route, read-only boundary, mutation declaration, effects declaration, checks, findings, and unavailable evidence. A prompt echo, partial JSON, wrapper `0`, `logout`, or route marker is not a verdict.

## Route-probe boundary

A fixed-marker probe using the same model/provider/sandbox only proves minimal launcher reachability and records the observed route header. It does not prove:

- substantive token/quota entitlement;
- enough context window for the packet;
- completion before the review timeout;
- a durable `-o verdict.json` file;
- candidate immutability during the review; or
- acceptance-quality evidence.

Therefore, a passing marker followed by `124` is still a verifier transport/capacity failure, not a candidate rejection.

## Evidence-first recovery

Before any retry:

1. Leave the original transcript and any non-empty output untouched.
2. Read the transcript tail and search for a complete recoverable JSON object.
3. Recompute the candidate and frozen-snapshot path set, file hashes, pin digest, manifest digest, and generated-artifact count.
4. Confirm the candidate did not change while the reviewer ran.
5. Inspect the CLI header for the actual model, provider, sandbox, reasoning effort, and client version.

If the candidate or snapshot drifted, discard the review and issue a successor pin. If the candidate is unchanged and the packet is too broad, make one materially compact retry in a fresh versioned run directory.

## Same-model default-route recovery

Some locked Sol lanes document one additional recovery after a provider-specific attempt fails with timeout, reconnect exhaustion, or missing durable output:

```sh
python3 -c 'import sys; sys.stdout.write(open("verifier-brief.md", encoding="utf-8").read())' \
  | timeout 300 codex exec -m openai/gpt-5.6-sol \
      -c model_reasoning_effort=xhigh \
      -s read-only --skip-git-repo-check --ephemeral \
      -o verdict.json - > substantive-stdout.log 2>&1
```

This recovery must be explicitly allowed by the lane contract. It keeps the exact model, read-only boundary, candidate pin, and independent verifier role, while removing the provider override. Record the resulting transcript header's actual provider rather than assuming it changed; a default route may still resolve to Routera.

The default-route recovery is not permission to switch to Terra, Grok, Hermes self-review, a same-lineage worker, or an uncontracted human/model route. Use unique output paths and a fresh route probe. If the default-route recovery also reaches `124`, exits without complete JSON, mutates the packet, or mismatches the candidate identity, classify the candidate `BLOCKED` and stop. Do not launch another review without an explicit route-contract change.

## Durable evidence checklist

Record:

- exact candidate/pin/manifest identity;
- route-probe transcript and durable marker;
- substantive transcript path and SHA-256;
- durable verdict path and SHA-256, or explicit `MISSING`;
- process exit code and timeout bound;
- candidate/snapshot post-review integrity;
- unavailable checks and remaining owner action;
- `mutations: none` and `effects: NOT_PERFORMED` when verified.

A blocked verifier does not authorize deployment, publication, messaging, restart, migration, credentials, or any other external effect.
