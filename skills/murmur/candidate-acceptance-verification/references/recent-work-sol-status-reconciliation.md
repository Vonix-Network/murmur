# Recent-work Sol status reconciliation

Use this reference when the owner asks which recent workstreams are still waiting on exact independent Sol verification, especially across multiple sessions or threads. This is a read-only status procedure; it does not dispatch, retry, stop, accept, deploy, or publish anything.

## Contract

A status answer must distinguish **active verification**, **blocked/no verdict**, **explicitly waived**, **advisory-only**, and **complete ACCEPT/REJECT**. Do not collapse them into “waiting,” “passed,” or “done.” A route probe proves reachability only; it is not substantive review evidence.

## Procedure

1. **Bound the window.** Obtain the current UTC time with a system read and define the requested interval. Enumerate recent session records using the session-history tool, but treat history as secondary context: when a candidate, process, log, or durable verdict is accessible, inspect that direct source first.
2. **Build a lane ledger.** For every relevant workstream record: session/link, title, candidate and pin identity, exact scoped paths, last durable artifact, expected verdict path, route/model identity, process state, substantive verdict, effect state, and owner authority.
3. **Reconcile live state once.** Inspect the candidate identity and declared path/hash evidence, the verifier process state, the expected output file, and the latest run log. Do not launch a duplicate verifier or poll repeatedly after the owner has asked for a status checkpoint.
4. **Classify the lane:**
   - `VERIFYING`: the exact independent verifier process is still live against the pinned candidate; no final verdict exists yet. Report it as active, not accepted and not failed.
   - `BLOCKED_NO_VERDICT`: the process ended or failed, and the durable output is missing, empty, partial, stale, candidate-mismatched, or otherwise lacks a complete structured verdict. Preserve the candidate unaccepted.
   - `WAIVED`: the owner explicitly removed Sol from this workstream's required gate. Report the waiver plainly; another worker/reviewer result is not Sol evidence.
   - `ADVISORY_ONLY`: Sol or another reviewer supplied a recommendation or feasibility analysis, but the contract does not require or permit treating it as candidate acceptance.
   - `ACCEPT` / `REJECT`: only when the complete structured result, exact candidate identity, transcript/header route identity, read-only boundary, and required check evidence have all been read back and independently matched.
5. **Separate route from substance.** A fixed-marker result such as `SOL_ROUTE_PROOF_OK`, a clean transport exit, a process notification, or a model name in prompt prose establishes neither a substantive verdict nor acceptance. Substantive quota, entitlement, reconnect, sandbox, or output failures are verification blockers/no verdict unless the verifier produced a complete structured `BLOCKED` packet.
6. **Separate acceptance from effects.** A Sol `ACCEPT` does not authorize deployment, publication, restart, migration, credential changes, messaging, billing, DNS, or other external effects. A lane may be accepted while its effect handoff remains withheld; a lane with a waiver may still be candidate-only if another gate is required.
7. **Report tersely in this order:** current active task; completed gates; remaining lanes and their classification; blockers/owner authority; ETA only when a real bounded process estimate exists. Otherwise state that no reliable ETA is available. Include evidence paths, not raw credentials or sensitive traces.

## Required negative cases

- Do not call an active verifier “stalled” merely because its output file is not present.
- Do not call a missing output file a rejection without inspecting process state and the run log.
- Do not treat Grok/Luna/worker review prose as exact Sol evidence.
- Do not treat an owner-approved Sol waiver as a Sol pass.
- Do not treat `NOT_RECOMMENDED` or a feasibility advisory as acceptance or rejection of a release candidate.
- Do not infer that a source change, build pass, service-active state, or deployment-preparation backup means the effect occurred.
- Do not use an old session's final message to override a newer candidate pin or live artifact state.
- Do not retry or poll a verifier merely to make a status response look complete; preserve uncertainty explicitly.

## Minimal status vocabulary

Use stable labels such as `VERIFYING`, `BLOCKED_NO_VERDICT`, `WAIVED`, `ADVISORY_ONLY`, `ACCEPT`, `REJECT`, `EFFECT_WITHHELD`, and `RUNTIME_UNAVAILABLE`. Explain the label in one short sentence and bind it to the exact evidence path or live process observation.