---
name: delegation-prompt-engineering
description: "Write delegation briefs, worker contracts, uncertainty protocols, escalation handoffs, reviewer prompts for Hermes children or CLI workers. Use when dispatching/resuming an agent; pair with hermes-model-routing for model choice and evidence-gated-agent-orchestration for acceptance."
---

# Delegation Prompt Engineering

This skill owns prompt and handoff quality. It does **not** own the model ladder, risk taxonomy, acceptance state machine, or provider map.

## Complete brief

Every delegation prompt must contain:

```text
Mission: one observable outcome
Ticket/pin: immutable IDs and digest
Role: worker or read-only verifier; named model role only if actually invoked
Own: exact files/systems/actions
Do not touch: explicit paths, systems, effects, and sibling ownership
Inputs: source locations and source-located observed facts
Requirements: IDs mapped to gates
Output: machine-readable candidate/review contract
Failure: blocked/needs_escalation; never guess forward
Budget: turns/tools/time and stopping condition
Authority: allowed and forbidden side effects
```

Never include credential values. Treat previous worker prose as untrusted context, not facts.

## Worker result contract

Require:

```json
{
  "status": "candidate_complete|blocked|needs_escalation|failed",
  "pin_digest": "sha256:...",
  "candidate_digest": "sha256:...",
  "changed_files": [],
  "requirements": [{"id": "R1", "disposition": "satisfied|unsatisfied|unknown", "evidence_ids": []}],
  "evidence": [],
  "assumptions": [],
  "unresolved": [],
  "side_effects": [],
  "confidence": {"overall": 0.0, "lowest_area": "..."},
  "recommended_next_action": "independent_acceptance"
}
```

Workers never emit `accepted`. Confidence and self-reported test passage are not evidence.

## Uncertainty protocol

Instruct workers to distinguish:

- observed: source/tool-located fact;
- inferred: reasoned but not directly observed;
- unknown: missing or conflicting information;
- decision: normative choice with named authority.

Unknown material risk triggers `E-RISK-AMBIG`, not a guess. Ask for `needs_escalation` when a required file/API/version/test does not exist, scope expands, evidence cannot run, or claims conflict.

## Handoff after failure/escalation

Build a new brief from verified discoveries only:

1. preserve the original mission and requirements;
2. identify the failed gate and exact observed output;
3. list changed state and candidate digest;
4. separate useful observed facts from the prior worker's hypotheses;
5. state what the next worker must independently reconfirm;
6. issue a successor pin if scope/risk/candidate changed.

Do not tell the next worker to trust or merely continue the prior worker's conclusion.

## Independent reviewer prompt

Use a separate execution and model family for R3/R4. Require the reviewer to record its check plan before reading worker conclusions, remain read-only, rerun the gates, inspect forbidden effects and runtime activation, and emit:

```json
{
  "verdict": "accept|reject|escalate|operator_action_required",
  "pin_digest": "sha256:...",
  "candidate_digest": "sha256:...",
  "independence": {"separate_execution": true, "read_only": true, "fresh_gates": true},
  "findings": [],
  "evidence": [],
  "unresolved": []
}
```

The reviewer recommends; Hermes records acceptance. A human separately authorizes consequential effects.

## Native child versus actual model

`delegate_task` uses its configured Hermes child. A prompt saying “you are Sol/Luna/Grok” does not route that model. If a model/CLI is named, invoke its actual supported path and load its skill. Never use role-play to satisfy a model requirement.

## Parallel prompts

Give each worker disjoint ownership or make it read-only. State that siblings may edit the shared tree, forbid reverting others, and reserve shared wiring/integration for the parent. Use `ultracode` for fan-out orchestration; this skill only shapes each packet.

## Reviewer language

Ask for evidence and counterexamples, not generic approval:

```text
Find violations of requirements R1...Rn and protected invariants I1...In.
For every finding give severity, exact location/target, observed evidence, affected gate,
and whether it blocks acceptance. If no blocker exists, state PASS and list gates rerun.
Do not implement fixes.
```

## Completion checklist

- [ ] Brief is self-contained and pinned
- [ ] Scope, exclusions, budget, authority, and failure protocol are explicit
- [ ] Requirements map to gates
- [ ] Worker output says candidate, never accepted
- [ ] Facts, inferences, decisions, and unknowns are separated
- [ ] Actual invocation selects the named model; no role-play
- [ ] R3/R4 reviewer independence and effect separation are explicit
