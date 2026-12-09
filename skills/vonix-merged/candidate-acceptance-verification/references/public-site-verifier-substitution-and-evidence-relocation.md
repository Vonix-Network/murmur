# Public-site verifier substitution and evidence relocation

Use this reference when an owner explicitly replaces the normal independent reviewer, or when a verifier cannot see evidence generated under a disposable path.

## Route substitution

1. Stop the superseded reviewer chain. Do not use its completed exit status or partial report as acceptance.
2. Preserve the old output and run log as historical evidence, but mark them invalid for the current acceptance decision.
3. Run a bounded non-sensitive probe for the exact replacement model/provider before substantive review. Read back the transcript header, model, provider, durable output, and exit code.
4. Launch the replacement reviewer read-only against a fresh exact candidate pin. The replacement is independent only within the current candidate lane; it is not a universal substitute for every risk class.

For the owner-approved Terra branch used in the public-site class:

```text
model:    openai/gpt-5.6-terra
provider: routera
client:   Codex CLI
sandbox:  read-only
```

A probe result such as `ROUTE_PROBE_OK` proves transport/model reachability, not review quality or acceptance.

## Evidence relocation

A verifier must be able to read every acceptance-relevant artifact. If evidence was generated under a path the verifier cannot see or if the path may be ephemeral:

1. Preserve the source candidate and prior packet; do not modify them in place.
2. Copy build output, standalone runtime, QA JSON, screenshots, and relevant reports into a unique verifier-visible path, preferably under `/tmp/<successor>-evidence/`.
3. Read back each copy, record byte count and SHA-256, and compare the copy hash with the original before dispatch.
4. Bind the relocated paths and hashes in a successor pin. A source-identical pin is still a successor when the acceptance evidence or evidence paths change.
5. Recompute and independently check the pin digest after writing the pin. Do not dispatch while any declared path is missing or any hash is stale.
6. Instruct the reviewer to verify the relocated paths and distinguish local disposable evidence from production state.

## Canonical pin digest

Include the recipe in the pin itself so an independent reviewer does not have to infer it:

```text
canonical_json_sha256: compact UTF-8 JSON; recursively sort object keys; preserve list order; omit only top-level pin_digest
```

To verify, parse the pin, remove only the top-level `pin_digest`, recursively sort JSON object keys while preserving array order, serialize compact UTF-8 JSON, and SHA-256 the bytes. A digest that cannot be reproduced from the pin and recipe is an evidence blocker.

## Verdict handling

- `ACCEPT` is valid only when the exact unchanged candidate, all required gates, and all required artifacts are independently verified.
- `REJECT` requires concrete candidate findings; repair them on a successor candidate and rerun the full evidence loop.
- `BLOCKED` caused by missing verifier-visible evidence is an evidence-environment blocker, not acceptance and not automatically a candidate defect. Relocate evidence and issue a successor pin.
- Clean transport, process completion, HTTP 200, server readiness, or parent-owned green QA never substitutes for the structured independent verdict.
