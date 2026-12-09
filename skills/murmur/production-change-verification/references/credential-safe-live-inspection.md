# Credential-safe live inspection

Use this reference before any R3/R4 preflight that touches live configuration, environment files, service definitions, process arguments, provider registries, or protected control-plane metadata.

## Safe inspection pattern

1. Classify the source as potentially protected before reading it. Treat config and environment files as secret-bearing even when the requested fact is only a model, provider, port, or enabled flag.
2. Do not call `read_file` or content `search_files` on the raw source when values may be exposed. Use a bounded parser or approved metadata route that emits only a predeclared allowlist of non-secret fields, types, counts, hashes, and present/absent state.
3. Apply deny-by-key before output. Suppress keys containing `key`, `token`, `secret`, `password`, `credential`, `cookie`, `authorization`, or `connection`, including nested maps and environment-variable names. Never rely on post-extraction redaction.
4. Keep the metadata result separate from effect authority. A sanitized provider name, active PID, or parsed boolean does not authorize mutation or restart.

## Contamination stop rule

If a credential-bearing value enters tool output:

- stop the candidate, review, delegation, and effect route immediately;
- do not quote, summarize, copy, transmit, persist, or reuse the value;
- record only `E-SENSITIVE-ROUTE`, the source class, and that the value was not retained;
- terminate dependent review processes;
- require approved credential rotation/invalidation and a clean successor pin before resuming.

Do not continue by switching to a narrower query in the same contaminated workstream. A later sanitized read is fresh evidence only after credential hygiene and successor-pinning are complete.

## Report fields

Report: source class, safe metadata fields inspected, forbidden fields suppressed, contamination status, effects performed (`NOT_PERFORMED` if stopped), closure path, and owner action. Never include protected values in the report.
