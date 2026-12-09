# ADR-0001: Murmur 1.0.0 — combined worker engines (ZeroClaw + OMP + Hermes)

- Status: PROPOSED v2 (candidate — independent advisory review + owner approval required)
- Date: 2026-12-09 (v2 same day)
- Version target: **1.0.0** (owner directive 2026-12-09: the best-of-three engine merge is IN SCOPE for 1.0.0; the release ships only when the combined engine is ready and verified)
- v2 owner correction 2026-12-09: **the best-of-three is Hermes + OMP + ZeroClaw.** NemoClaw was evaluated and is **out of scope** — not part of the 1.0.0 engine combination.

## Context

Murmur 1.0.0 ships the ZeroClaw v0.9.0 engine with the Hermes-derived 357-skill
library. The owner directs the combination of:

- **ZeroClaw** — the runtime kernel: daemon, channels, config schema, gateway,
  provider routing, the task/Kanban control plane.
- **Oh My Pi (OMP, MIT)** — Rust coding-agent engine: edit engine
  (line-anchored patch/hashline, streaming previews, atomic apply), 67
  in-process builtins + process builtins, TUI, multi-provider routing, MCP.
- **Hermes** — orchestration doctrine, the 357-skill library, evidence-gated
  acceptance, multi-profile dispatch, skills-as-references authoring.

Goal: the most optimal, performant **worker engines** — Murmur's builder/worker
agents gain OMP-grade edit/execution machinery inside the ZeroClaw kernel,
driven by Hermes-grade skill and orchestration doctrine.

## Evaluated and excluded

- **NemoClaw (NVIDIA, Apache-2.0)** — OpenShell sandboxing + managed inference.
  Evaluated as a sandbox source; the owner's v2 correction excludes it from the
  1.0.0 combination. Sandboxing for untrusted execution remains a ZeroClaw
  kernel concern (existing approval/trust boundaries) until separately directed.

## Direction (candidate, not yet accepted)

1. **Engine layering**: ZeroClaw remains the runtime kernel; OMP's edit engine
   and builtins are consolidated as the worker execution layer; Hermes doctrine
   (skills, evidence gates, dispatch) drives orchestration on top.
2. **License compatibility**: OMP (MIT) is compatible with our MIT OR Apache-2.0
   dual license; vendoring follows upstream NOTICE conventions.
3. **Skills continuity**: the 357-skill library is untouched; new engine
   capabilities surface as new skills and upgraded existing ones (changelog
   covers all agents).
4. **Versioning**: within the 1.0.0 target per owner directive; any breaking
   config/engine change would force 2.0.0 discussion instead.

## Open questions for the advisory review

- Which OMP crates vendored vs. re-implemented against ZeroClaw traits?
- Sandbox policy for untrusted execution with NemoClaw excluded?
- Performance targets for the combined worker engine (benchmarks to define)?

## References

- https://github.com/can1357/oh-my-pi (MIT)
- NemoClaw: evaluated 2026-12-09, excluded by owner correction (v2)
- ADR pending: skills-consolidation policy for public vs. internal bundles
