# Model-route preflight and audit fallback

Use before dispatching a high-tier or independent audit worker.

## 1. Prove the exact lane before sending the full packet

1. Verify the requested **model ID + provider + wire route** through the actual launcher that will run the work.
2. Run a tiny non-sensitive, read-only availability probe when the route is newly configured, has not been exercised recently, or the model is a locked verifier.
3. Record only structural evidence: provider name, model ID, endpoint/API family, session ID, error class, and timestamp. Never print or copy credentials.
4. Only then dispatch the full bounded packet.

A local CLI and an application-managed provider can use separate credential injection paths. Do not infer that one proves the other; do not transfer secret values between them. Prefer the approved launcher that already owns the credentials.

## 2. If the verifier route fails

- Treat timeout, unavailable-model response, or credential-binding failure as `E-PROVIDER`; it yields **no verifier evidence**.
- Preserve the candidate and all existing deterministic evidence.
- Try only the pre-authorized same-risk fallback after a route preflight succeeds.
- If no eligible verifier route is available, stop the verifier-dependent decision and report the unavailable gate. Never rename another model or worker as the required verifier.
- A non-sensitive, recorded small-work fallback may be used only when policy explicitly permits that exact model/provider combination.

## 3. Cache-aware worker supervision

- Confirm actual model progress within 1–2 minutes, then use a five-minute heartbeat rather than token-burning poll loops.
- Cache telemetry is diagnostic, not an acceptance gate. High cache reuse commonly follows stable prefixes; dips after changed files, tool schema/output churn, or expanded context are expected.
- Keep stable instructions and static context early; keep volatile diffs, tool dumps, and screenshots compact and late. Reuse a live worker session for related inspect → repair → verify work when scope remains pinned.

## Evidence note

A worker’s exit code, self-reported screenshot, or cache percentage never accepts a candidate. Parent-owned or independent reruns must bind results to the exact candidate after its last change.
