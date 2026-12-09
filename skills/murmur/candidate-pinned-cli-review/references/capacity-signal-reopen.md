# Owner-capacity signal reopening for candidate verification

Use this when an owner explicitly reports that a previously unavailable verifier route should work again after a no-verdict timeout or entitlement interruption.

## Boundary

A capacity signal is permission to re-evaluate the blocked verification lane, not proof that substantive review capacity has returned. It does not change the candidate, make a route probe substantive, or authorize acceptance/effects. Keep the implementing worker, independent verifier, Hermes acceptance, and owner effect authority separate.

## Reopen sequence

1. Preserve every prior transcript, output path, timeout code, and blocked disposition. Never overwrite a non-empty result or reinterpret a partial transcript.
2. If the candidate source is unchanged, reuse the exact frozen candidate and snapshot; do not create a successor merely for transport recovery. If any source, test, documentation, manifest, prompt, or generated-artifact state changed, create a successor pin and rerun parent gates first.
3. Recompute the canonical pin digest, manifest digest, allowlisted path set, per-file hashes, candidate ID, branch/base identity, and generated-artifact count. Verify no verifier process remains and record the fresh preflight.
4. Create a new versioned verifier run directory with a new brief, `prepare.json`, route probe, transcript, and verdict path. Do not reuse old output locations.
5. Run a tiny fixed-marker probe with the exact verifier model, provider selector, sandbox, and reasoning setting. Capture the CLI header and observed provider. A successful marker proves only minimal launcher reachability; it does not prove substantive quota, context capacity, completion time, or durable `-o` output.
6. Use a compact packet: exact candidate identity and hashes, only acceptance-critical files/checks, focused semantic probes, and parent-owned deterministic gate summaries. Forbid recursive listings, cache/environment searches, full-suite reruns, verbose dumps, and unrelated runtime work.
7. Require one complete JSON object at the unique output path and in captured stdout, with exact candidate identity, route, checks, findings, unavailable evidence, mutations, and effects. Validate it parent-side after process exit.

## Timeout interpretation

GNU `timeout` exit `124` means the wall-clock wrapper reached its bound and terminated or outlived the bounded CLI call. It is an operational **no-verdict** signal—not a candidate test failure, provider verdict, or proof of balance exhaustion. A passing route probe followed by substantive `124` still means verifier capacity/completion is unproven.

After completion, search the preserved transcript for one complete parseable contract object. A prompt echo, route marker, partial JSON, normal wrapper exit, or prose summary is not a verdict. If `verdict.json` is absent and no complete object is recoverable, mark the attempt `BLOCKED`.

## Retry ceiling

An explicit owner reopening may justify a fresh attempt under the same contract, but it must remain bounded and versioned. Do not launch overlapping runs. After the compact retry and any explicitly documented same-model default-route recovery fail to produce a complete verdict, stop and remain blocked unless the owner explicitly changes the verifier contract or supplies a new independent lane. Never substitute the implementing worker, Hermes self-review, a different model, or stale predecessor evidence.

## Closure

Run a fresh read-only candidate/snapshot integrity check after every reopened attempt. Confirm exact path/hash equality, zero owned generated artifacts, no verifier mutation, and no external effects. Record the route probe and substantive outcome separately. A candidate with passing parent gates but no independent verdict remains unaccepted.
