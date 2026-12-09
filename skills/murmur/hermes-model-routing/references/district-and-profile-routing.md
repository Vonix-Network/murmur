# District And Profile Routing

> Extracted from SKILL.md 2026-07-25 to cut always-loaded cache-write cost.
> Load via skill_view(name='hermes-model-routing', file_path='references/district-and-profile-routing.md').

## District and business-profile routing

Persistent project/business profiles such as Minecraft, Tectonic, and Vonix Ops are **durable domain control planes**, not model assignments. Their stable state is skills, repository knowledge, ADRs, decisions, evals, and evidence. Grok, Luna, Terra, Sonnet, Opus, Fable, and Sol are temporary execution or verification engines selected per task.

Before district dispatch, classify domain, data class, R0–R4 risk, task class, C0–C4 complexity, breadth, context size, modality, quality floor, verifier independence, economics, and effect authority. Unknown risk remains at least R3.

Use the quality-first economic rule: **select the cheapest route already proven to clear the required quality floor**. When no representative district eval exists, begin with the stronger allowed model to establish the ceiling, then challenge cheaper routes on the same pinned cases. Do not let a cost multiplier override risk, data-class approval, verifier independence, or required capability.

When diagramming the topology:

- show Oro's face, state, premium-advisor, and independent-verifier routes explicitly;
- never draw Luna or any worker model as controlling a district/business;
- state in text that district identity/policy/evidence is durable while models are temporary;
- label unverified provider multipliers as unknown;
- visually verify full-resolution readability, contrast, clipping, overlaps, and semantic arrow direction before delivery.

**Visual verification alone is not sufficient.** Vision analysis is reliable for aesthetic and semantic judgement, unreliable for existence claims, and wrong for pixel geometry. Confirm structure with `querySelectorAll(...).length` and geometry with `getBoundingClientRect()` before repairing anything a screenshot appears to show. Read `references/topology-artifact-visual-verification.md` for the measured procedure, including the stitched-capture phantom-duplicate trap, the reveal-animation invisibility bug, canvas sizing, evidence-table column semantics, and the requirement that a decision artifact actually state its decision. Read `references/rendered-artifact-vision-arbitration.md` for how to arbitrate a vision finding against the DOM in both directions — geometry claims lose to measurement, aesthetic claims are not refuted by a passing measurement, and vision's OCR of text/data is not trustworthy. (These belong here because the governing `claude-design` and `dogfood` skills are bundled and unpatchable.)

Read `references/district-quality-routing.md` for the complete task envelope, capability ladder, and diagram gate. Read `references/vonix-cost-provider-matrix.md` for the dated public cost anchors and revalidation rules. Read `references/model-capability-evidence.md` for dated third-party benchmark evidence behind the current ladder — including why Fable 5 is not the face, why Grok 4.5 is a capable rather than merely cheap bulk lane, and the measured face weakness that keeps Sol risk-triggered.

## Domain map

- UI/CSS/mock-off frontend and scoped non-sensitive work: Grok planner/delegator with Luna or an explicitly selected candidate worker.
- Narrow typed/schema-bound implementation: Terra.
- Auth, RLS, tenant isolation, billing, transactions, migrations with data, control-plane correctness: Luna direct.
- High-risk audit/final verification: Sol read-only.
- Multi-agent disagreement: Grok may surface the disagreement but may not accept it; Opus reviews elevated structure, Sol gathers fresh high-risk evidence, and a named human breaks effect-authority ties.
- Production MCP, deployment, publish, external post, destructive action: no model acts without separately pinned human authority.

Do not wait for three failures before routing R3/R4 correctly. The same deterministic gate failing twice triggers a repair-tier escalation (`E-REPEAT`); it does not create a Sol implementation role.
