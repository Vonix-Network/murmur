# EGM personas, standards, and finding contract (verified from upstream repo)

All content below is condensed from actual files in google/elephant-goldfish-model (Apache 2.0): `agents/*.md`, `resources/document_standards/*.md`. Every goldfish is STRICTLY read-only, stateless (no conversational history, naive fresh reader), no chitchat, plain natural-language findings.

## Personas — BRAINSTORM lens vs REVIEW role

| Agent file | BRAINSTORM dimension (lens) | REVIEW role / audit vectors |
|---|---|---|
| `zoom_out.md` (egm-zoom-out) | Contrarian / YAGNI & code minimization | Skeptical Architect: context sufficiency, YAGNI violations, reinventing the wheel (MUST code-search for reuse), premature optimizations, altitude drops (weeds), architectural dead-ends, root-problem focus. Enforces zoom-out-standard. |
| `design_critic.md` (egm-design) | Cost, Quota & Token Economics | Hostile Design Critic: standard compliance gaps, faulty assumptions (unbacked assertions), unmitigated risks (scalability, SPOF, security, ops complexity). |
| `comprehension.md` (egm-comprehension) | UX & Developer Ergonomics | Naive Reader: paraphrase FIRST under "What this proposes" and "How the existing system works, per this document" (2-5 sentences each; unparaphrasable section = 🔴 Blocker; wrong paraphrase = finding); undefined/unlinked concepts, assumed workflow prerequisites, vague explanations. Knows software, not this project — flag only project-specific terms left undefined. |
| `implementation_readiness.md` (egm-implementation-readiness) | Migration & Backward Compatibility | Pragmatic Tech Lead: actionability ("Do I know exactly what to code, where, and how?"), design gaps left to the implementer, standard readiness gaps (missing schemas, migration steps, test assertions). |
| `codebase_details.md` (egm-codebase-details) | Observability & SRE Debuggability | Pedantic Quality Auditor: map scope → read code → verify docs match; missing logic detail, unstated assumptions (hardcoded constants, env vars, deps), undocumented edge cases, test-infrastructure neglect; "Contradicts the Code" = 🔴 Blocker; "Non-Existent References" checked for every current-state citation (proposed files are NOT findings). |
| `structural.md` (egm-structural) | Long-Term Tech Debt & Maintenance | Layout Validator: missing required headers vs standard, heading-hierarchy violations, malformed markdown, link compliance. |
| `style.md` (egm-style) | Objective Framing & Scope Precision | Technical Copy Editor: hyperbole/marketing fluff, jargon/buzzwords, filler wordiness, subjective quality judgments, synonym redundancy. |
| `synthesizer.md` (egm-synthesizer) | — (swarm compiler) | Spawns reviewers (optionally two instances A+B per reviewer for recall), dedupes, groups by severity, normalizes refs, writes report artifact, sends one summary with per-reviewer status (completed | not run). |
| `bootstrap_orchestrator.md` | — (docs bootstrap) | Partitions repo subtrees, spawns doc workers, docs only, verifies contract accuracy vs codebase. |

## Standards

- **feature-spec-standard** — spec passes if a competent engineer/fresh AI session unfamiliar with the codebase understands feature, motivation, trade-offs; MANDATORY evaluation of alternatives (single-path proposals fail); explicit risks & limits (failure modes, security, scalability, mitigations); covers problem statement, goals & non-goals, proposed architecture, alternatives considered, risks & mitigations.
- **implementation-readiness-standard** — plan passes if a fresh engineer executes it correctly first attempt with ZERO design/architectural choices left to the implementer (Zero-Decision Rule); work phased so each phase leaves a buildable, testable state; target scope (files created/modified/deleted), actionable steps per file, test plan with happy path + edge cases.
- **zoom-out-standard** — design passes if it solves the ROOT problem simply, leverages existing infrastructure/conventions, no premature optimization or speculative features, right abstraction boundaries. Prerequisite: context sufficiency (fail immediately if objective is undeterminable). Anti-weeds: high-level sections stay at architecture/interface/data-flow level; workarounds vs structural fixes; right placement; codebase reuse with dependency-boundary check; flag anti-patterns (auth bypass, hardcoded deploy config).
- **heilmeier-standard** — proposal must answer: Objectives (no jargon), State of the Art, New Approach, Impact, Risks, Cost, Timeline, Metrics & Exams.
- **re-implementation-standard** — doc passes if a fresh engineer writes functionally identical code using ONLY the doc (Zero-Assumption Rule). Include external contracts, behavioral rules, performance constraints; exclude syntax, internal organization, non-observable structures. Used for codebase-state docs (NOT for comprehension stage).

## Finding contract (every goldfish output)

Severity: 🔴 Blocker | 🟡 Major | 🟢 Nit. Each finding: severity, affected scope (line numbers or section heading), discrepancy description, rationale. Findings go to report files, not parent chat.

## Synthesizer report format

```markdown
# Goldfish Review Report

**Target:** `[TargetFile]` (`[LineRange]`)

## Reviewer Status
| Reviewer | Status |
| --- | --- |
| `[agent-shortname]` | [completed | not run] |

## Prioritized Findings (Blockers -> Major -> Nits)
### [Issue Name] - Severity: [Blocker | Major | Nit]
* **Reviewer Lens:** `[agent-shortname]`
* **Affected Scope:** `[Lines Start-End]` (or section header)
* **Discrepancy Description:** [gap]
* **Rationale & Recommendation:** [reason and guidance]
```

## Failed reviewer rule

A reviewer that times out, fails, or returns no report did NOT review. Retry once; if it fails again record "not run" in the report. Never count it as a reviewer with zero findings.
