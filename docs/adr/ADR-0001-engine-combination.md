# ADR-0001: Murmur 1.0.0 — combined worker engines (OMP + NemoClaw + Hermes)

- Status: PROPOSED (candidate — independent advisory review + owner approval required)
- Date: 2026-12-09
- Version target: **1.0.0** (owner directive 2026-12-09: the best-of-three engine merge is IN SCOPE for 1.0.0; the release ships only when the combined engine is ready and verified)

## Context

Murmur 1.0.0 ships the ZeroClaw v0.9.0 engine with the Hermes-derived 357-skill
library. The owner directs the next update to combine:

- **Oh My Pi (OMP, MIT)** — Rust coding-agent engine: edit engine
  (line-anchored patch/hashline, streaming previews, atomic apply), 67
  in-process builtins + process builtins, TUI, multi-provider routing, MCP.
- **NemoClaw (Apache-2.0)** — NVIDIA OpenShell sandboxing with managed
  inference; secure agent execution surfaces for Hermes/LangChain/OpenClaw
  agents.
- **Hermes** — orchestration doctrine, the 357-skill library, evidence-gated
  acceptance, multi-profile dispatch.

Goal: the most optimal, performant **worker engines** — Murmur's builder/worker
agents gain OMP-grade edit/execution machinery inside NemoClaw-grade
sandboxing, driven by Hermes-grade skill and orchestration doctrine.

## Direction (candidate, not yet accepted)

1. **Engine layering**: ZeroClaw remains the runtime kernel; OMP's edit engine
   and builtins are consolidated as the worker execution layer; NemoClaw's
   OpenShell becomes the sandbox provider for untrusted execution.
2. **License compatibility**: OMP (MIT) and NemoClaw (Apache-2.0) are both
   compatible with our MIT OR Apache-2.0 dual license; vendoring follows each
   upstream's NOTICE conventions.
3. **Skills continuity**: the 357-skill library is untouched; new engine
   capabilities surface as new skills and upgraded existing ones (1.1.0
   changelog covers all agents).
4. **Versioning**: 1.1.0 minor bump (additive); any breaking config/engine
   change would force 2.0.0 discussion instead.

## open questions for the advisory review

- Which OMP crates vendored vs. re-implemented against ZeroClaw traits?
- OpenShell integration shape (crate feature vs. sidecar vs. provider)?
- Performance targets for the combined worker engine (benchmarks to define)?

## References

- https://github.com/can1357/oh-my-pi (MIT)
- https://github.com/NVIDIA/NemoClaw (Apache-2.0)
- ADR pending: skills-consolidation policy for public vs. internal bundles
