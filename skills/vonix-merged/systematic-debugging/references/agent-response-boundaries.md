# Agent response boundary investigation

Use for blank chat replies, missing final text, and turns incorrectly shown as successful.

## Trace in order

1. Identify the served application revision and affected request/session without exporting private transcripts or credentials.
2. Inspect provider decoding: content, tool calls, refusal/error fields, finish reason, and usage metadata. Check whether decoding silently discards a termination signal.
3. Inspect the agent decision: determine which conditions yield Completed, a limit stop, an error, or intentional silence. Distinguish an empty tool-only intermediate message from an empty terminal answer.
4. Inspect HTTP and SSE serialization separately; determine whether failure metadata survives both paths.
5. Inspect the UI fallback and completion state. A placeholder such as '(empty reply)' locates a rendering fallback, not the upstream cause.
6. Build a synthetic failing case that crosses the actual production decoder and turn loop. Do not reproduce their logic in the test helper.

## Fixture matrix

Exercise null, absent and whitespace-only content; valid tool-only messages; reasoning-only output; stop, length and content-filter termination; tool/iteration/deadline limits; explicit refusals; and intentional silent voice behavior. Keep reasoning private: do not render hidden reasoning as an answer to compensate for missing final text.

Treat this as an investigation matrix, not a predetermined repair. Choose behavior only after reproducing the relevant branch. Preserve typed failure reasons and safe usage metadata, and verify both buffered and streaming consumers.

## Repair proof

Run the regression against broken and repaired implementations, read the red failure reason, and confirm it describes the missing-answer consequence rather than a fixture/build error. Verify valid tool continuations and intentional silence remain correct. Do not introduce automatic retries without proving idempotency across tool effects and billing. Record separately whether the result is source-verified, locally exercised, or deployed; a next-update requirement is not a shipped fix.
