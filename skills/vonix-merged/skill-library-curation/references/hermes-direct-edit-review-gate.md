# Hermes-direct edit review gate

Use this gate for any direct edit to Hermes source, prompt assembly, runtime, configuration behavior, gateway code, or Hermes-owned tooling.

## Pre-edit

1. Classify the change. Unknown or correctness-sensitive Hermes behavior is at least R3; load `evidence-gated-agent-orchestration` and `hermes-model-routing` when routing, protected data, or consequential state is involved.
2. Inspect the live source/config and make a sanitized candidate packet: scope, affected files, current behavior, proposed behavior, invariants, tests, activation boundary, and rollback path. Never include credential values, private session contents, or credential-bearing config.
3. For material doctrine, prompt, or skill changes, request one complete independent read-only advisory review of the frozen candidate through the required route. Do not invoke both Opus and Sol by default; add a second reviewer only when the owner or a named lane contract explicitly requires it. For other correctness-sensitive changes, select the single verifier required by the risk contract.
4. The selected reviewer must not edit, deploy, restart, or accept its own lineage.

## Edit and deterministic checks

5. Create or confirm a rollback copy before mutation. Preserve unrelated work and use the smallest bounded edit.
6. Run syntax/compile checks, targeted tests, prompt/render checks, config validation, and fresh-process/runtime checks appropriate to the change.
7. For prompt or skill changes, compare fresh `hermes prompt-size --platform <surface> --json` output and verify both index and loaded-body behavior. A source diff alone does not prove activation in a running gateway.

## Post-edit

8. Build a new sanitized post-edit packet containing exact changed paths, candidate hash, command outputs, remaining blockers, and activation state.
9. Do not automatically dispatch another high-model review after apply. If the applied files differ from the reviewed candidate, or the risk contract explicitly requires post-edit verification, issue a successor pin and run one fresh independent read-only verifier against it.
10. Accept only when deterministic gates pass, the required review/verifier is candidate-bound and consistent with its role, and no unresolved blocker remains. If the required reviewer rejects or escalates, stop and repair/escalate rather than shopping for another verdict.

## Route and independence rules

- Opus 5 is an optional elevated structure/risk reviewer, not the everyday Hermes face.
- Sol is an approved independent GPT-5.6 read-only verifier when the risk contract selects it; it is not automatically paired with Opus and does not replace deterministic tests or effect authority.
- A same-execution or same-family response is not independent evidence.
- Acceptance authorizes candidate delivery/merge only. Restart, deployment, publishing, messaging, credential changes, and billing remain separately authorized effects.

## Approval-scanner workaround

Large inline shell commands that source an environment file and embed Python/JSON can be misparsed by command-approval scanners, including false hostname warnings caused by nested quotes. Do not weaken the scanner or retry the malformed command. Write the review program to a temporary mode-restricted file, keep the prompt sanitized, then run the short command that sources the approved environment file and invokes the script. Report only route/model names, status, structured verdict, and non-sensitive usage metadata.
