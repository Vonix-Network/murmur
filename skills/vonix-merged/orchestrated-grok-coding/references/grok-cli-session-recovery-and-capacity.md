# Direct Grok CLI session recovery and capacity handling

Use this reference when the owner selects authenticated Grok CLI execution for substantive candidate work.

## Keep four proofs separate

- **Route reachability:** `grok --version`, `grok models`, live help, and one fixed non-sensitive marker probe through the exact model.
- **Substantive availability:** a real implementation/advisory turn is accepted by the provider and produces usable activity.
- **Candidate completion:** the worker exits or emits its durable result, the tree is quiescent, the exact candidate identity is recorded, and the parent can rerun gates.
- **Acceptance:** independent verification and Hermes disposition; never a worker claim.

A marker such as `GROK_AUTH_OK` proves neither provider capacity nor code execution, durable result emission, or candidate completion.

## Session and transport rules

1. Read the installed `grok --help` before selecting flags; current help overrides older recipes.
2. Treat `--session-id <UUID>` as a new-session option. Resume an existing lineage with `--resume <ID>` or `--continue`; use `--fork-session` only for a deliberate successor lineage.
3. Keep prompts compact and point to the durable brief/pin instead of pasting large trees or logs. Keep each Grok 4.6 request below the long-context threshold.
4. If the CLI needs terminal behavior, a bounded PTY wrapper may transport it. Preserve output and exit status, but do not treat PTY success as candidate evidence.
5. Use one bounded worker with completion notification. Do not fan out duplicate workers or poll in a loop.

## Capacity or quota failure

If a substantive call returns a provider-capacity/quota error:

1. Classify the attempt as incomplete at the worker/route layer; it is not a code result.
2. Preserve the exact prompt, session ID, log, candidate tree, and error text outside the submission scope.
3. Do not accept, verify, or repair a candidate that lacks a durable result and reconciled implementation.
4. Re-run the fixed marker probe later through the same exact model and workspace.
5. Resume the original session if the CLI reports it is resumable. If the session is reserved/stale and cannot be resumed, create a fresh UUID and record it as a successor transport session under the same candidate pin; do not treat the old failed attempt as implementation work.
6. After any real worker activity, wait for quiescence, read the durable result, inspect changed paths, and run parent-owned gates before verifier dispatch.

The provider’s capacity is transient; do not encode one outage as a permanent tool refusal. The durable lesson is to separate route proof, substantive availability, and completion proof while preserving lineage and evidence.

## Host observation from 2026-09-03

On the Tectonic Agents rebuild host, CLI `1.0.13` listed exact model `grok-4.6`; the fixed marker probe exited `0`. A later substantive call returned HTTP 500 capacity text, and a fresh explicit-session direct `-p` dispatch subsequently showed real Grok implementation activity. This is evidence for the recovery sequence only, not a guarantee of provider availability or candidate completion.
