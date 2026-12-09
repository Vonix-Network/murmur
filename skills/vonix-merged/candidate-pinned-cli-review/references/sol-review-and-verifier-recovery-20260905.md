# SOL plan-review and verifier recovery

## Reusable sequence

1. Freeze the initial plan and canonical digest.
2. Probe the actual SOL launcher with an explicit no-inspection fixed-marker prompt; retain CLI version, model, provider, sandbox, and marker output.
3. Dispatch one compact read-only plan review. Require a durable structured verdict and, for revision, an exact `revised_plan_markdown` or equivalent complete successor plan.
4. If the review times out, preserve the transcript and inspect whether it is still progressing. Do not call the timeout a candidate failure. Issue at most one materially compact successor review with a new pin/brief/output path.
5. Adopt only a complete exact-identity revised plan. Start the first bounded milestone, not the entire epic.
6. For implementation candidates, run parent gates, freeze the candidate, then dispatch the named independent verifier.
7. If the named verifier fails for timeout, quota, balance, authorization, or incomplete output, record `BLOCKED`. Do not substitute `delegate_task`, Hermes self-review, the worker, or another model/provider unless the route contract explicitly permits that alternate lane.
8. Any approved route substitution requires a fresh probe, a new brief, unique evidence paths, exact candidate identity, and a new verifier result. Never reinterpret an old verdict or repair it in place.

## Evidence distinctions

- Route probe success proves only that a tiny request can answer; it does not prove substantive review capacity or durable output.
- A worker exit code and parent tests prove candidate/gate facts only; they do not prove independent review.
- A timeout, reconnect loop, missing output, or provider quota error is no verdict.
- A runtime-unavailable check remains unavailable even when static source/build checks pass.

## Session-derived pitfalls

- Keep the probe instruction explicit. `Reply with exactly MARKER` alone can cause the model to interpret the marker as a repository task and explore the checkout.
- Do not launch a native child as a verifier merely because the external CLI route is unavailable; the child is a different orchestration mechanism and has no automatic verifier-route authority.
- Use versioned successor paths for corrected briefs, pins, transcripts, and verdicts. Preserve invalid or incomplete attempts as provenance.
