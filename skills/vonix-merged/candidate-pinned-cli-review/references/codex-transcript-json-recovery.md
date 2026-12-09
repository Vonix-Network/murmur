# Codex transcript JSON recovery

Use this reference when a completed Codex review has a malformed wrapper result such as `NON_JSON`, while the preserved transcript may still contain a final structured verdict.

## Why the wrapper can fail

Codex transcripts can include:

- shell/tool output containing JSON objects;
- the model's final JSON verdict;
- token-usage trailers;
- a repeated final verdict emitted by the CLI.

A wrapper such as `start = text.find('{')` followed by `end = text.rfind('}')` does not identify one JSON document. It can concatenate unrelated objects and produce a false `NON_JSON` result.

## Recovery contract

1. Preserve the original transcript and wrapper-generated output. They are provenance and must not be rewritten in place.
2. Confirm the transcript header records the pinned route, model, provider, client version, sandbox, and reasoning effort.
3. Parse candidate top-level objects independently with `json.JSONDecoder.raw_decode` from each opening-brace position.
4. Keep only objects that contain the declared verdict keys and match the exact pinned candidate ID, commit, artifact SHA-256, and allowed verdict.
5. Select the final matching object, write its exact source slice to a unique versioned evidence path, and validate the read-back JSON.
6. Hash both the recovered verdict and the complete original transcript.
7. Generate a corrected acceptance record that points to the recovered verdict and completed transcript. Do not point acceptance at an empty/timed-out transcript, a wrapper-failure file, or a different verifier route.
8. Preserve any malformed acceptance draft as superseded provenance; do not repair it in place when it has already been written or referenced.

Use the companion script `scripts/recover_codex_verdict.py` for the bounded extraction. The script does not inspect environment variables, credentials, or unrelated filesystem paths and prints metadata only.

## Fail-closed conditions

Classify the review as `BLOCKED` when:

- no complete matching object is recoverable;
- the route header does not match the pin;
- candidate identity or artifact hash differs;
- the final object is incomplete or has an unapproved verdict;
- the transcript contains secret material;
- candidate files or acceptance-relevant evidence changed during review.

A recovered JSON object is still only verifier evidence. Hermes must independently reconcile it against the frozen pin, parent gates, artifact, runtime evidence, and effects boundary before granting acceptance.
