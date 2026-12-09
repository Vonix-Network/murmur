# Provider limits, watchdogs and durable reports

Use when provider availability, quota accounting, interrupted workers or recurring status checks affect a long build. Separate a real provider refusal from a local scheduling decision; preserve the exact candidate before recovery.

## Establish the actual budget and route

1. Record the owner's current provider/model/reasoning, allowance, used-versus-remaining meaning, applicable time window and concurrency limit in the task packet. Preserve a newer correction as a successor; do not silently reuse an older deadline.
2. Keep counters separate: raw input, cached-input subset, output, reasoning subset, provider-account usage and estimated cost. Do not add a cached subset to an already inclusive input total, or equate local cumulative raw tokens with a provider's billed/plan allowance without a verified accounting contract.
3. Timestamp an owner-supplied dashboard observation. It is an observation at that time, not a perpetual current balance. Retain local telemetry as diagnostic data and label any conservative guard explicitly; never present it as the provider meter.
4. Do not subdivide a shared allowance into arbitrary small lane cutoffs. Use only the limits required by owner authority or the named task contract. If the owner removes project-imposed limits, remove them from the executing consumer and pending continuations, not merely from a prompt or edited file that a running controller never reloads. Real provider and safety limits remain in force.
5. Reserve space for gates, final reports and the designated review without abandoning ordinary correctable work. A quiet or compiling job is not a quota failure. RPM is diagnostic, not a reason to manufacture requests or claim progress.

## Handle a real provider limit

1. Preserve the exact error, observation time, affected route/session and source/artifact identity. Distinguish plan exhaustion, rate throttling, entitlement and pre-inference launcher refusal; do not infer the diagnosis from an empty report alone.
2. Prevent new doomed launches or premature integration dispatch in the affected workflow while retaining existing work. Do not broadly kill sibling builds or restart obsolete controllers.
3. If a reset is reported, record it as an estimate derived from that observation. Use one appropriately authorized lightweight route probe after the estimated availability point, rather than repeated expensive model retries. A successful marker proves availability only, not completion.
4. Use an alternate provider/model only when authorized and eligible for the same data, role and authority contract. Reconcile old clients, leases, queued admissions and future launch consumers before switching. Keep completed components; continue interrupted sources under an explicit successor when the mechanism/model changes.
5. Resume the latest eligible candidate after read-back, not every held historical dispatcher. Confirm actual tools execute on the selected route before reporting recovery. Preserve partial reports and blockers if recovery fails.

## Watch progress without spending model calls on polling

1. Run deterministic checks through the owner's permitted durable mechanism: tracked completion events, a queue or detached service. Use cron only if that scheduling mechanism is authorized; do not introduce it when the owner requested no cron.
2. Persist per-lane source/test/artifact progress, lease/session identity, route, last gate, failure kind and next transition. Print only sanitized metadata; never dump environment/config values, keys, private payloads or hidden reasoning.
3. Wake a reasoning worker only for a real ready task, resumable failure or owner request. Logging an error is not recovery: bind each correctable condition to its scoped continuation, and actual safety/authority/provider blockers to an explicit held state.
4. Keep status delivery independent of implementation. A live notifier or stdout stream does not prove the owner received a message. Follow the applicable messaging procedure for an approved route, exact-target read-back and uncertain-delivery handling; never blindly resend an ambiguous attempt.
5. Escalate recurring identical failures or revise their bounded repair packet instead of looping unchanged prompts. Do not terminate active work merely because output is quiet or a duration estimate slipped.

## Require durable partials, not just a final promise

Assign a unique report directory under the task's managed scratch/evidence workspace. Require an early concrete checkpoint, incremental updates after real milestones, and a final structured report distinguishing implementation gaps from owner-only validation. Do not demand a fake code edit from an artifact-only lane.

Prove the unattended invocation and its approved scoped permissions before scaling. Avoid an interactive TUI for a headless worker; do not add blanket approval bypass flags to disguise a blocked permission prompt. A real approval requirement is a named blocker, not a healthy-looking background process.

On timeout or transport failure, inspect actual source, reports and owned processes before retrying. Reuse partial work and the valid same-session continuation when supported. Do not replace a productive partial implementation with another broad survey, or treat a clean wrapper exit as a successful report.

## Report the correct terminal state

A report may establish a preserved partial, a component-ready candidate, an integrated candidate or a genuine blocker. It does not establish acceptance or authorize deployment. Read live task/scheduler/process state before saying a watchdog is stopped; read actual gate/artifact evidence before saying the work is complete. Say plainly when notification cleanup is finished but product work is not.
