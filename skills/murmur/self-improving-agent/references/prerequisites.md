<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## Prerequisites

- Product boundary: tenant-owned agents versus platform-owned services.
- System-of-record schema, tenant isolation model, service identities, queues, schedulers, effectors, observability, backup/restore path, and owner authority map.
- Repository rules and current architecture docs. For Tectonic, read `AGENTS.md`, `AGENT-ARCHITECTURE.md`, `docs/architecture.md`, `docs/OPERATOR-SETUP.md`, and `QUALITY-BAR.md` with `read_file`.
- Load `evidence-gated-agent-orchestration` for unknown/R3/R4 or consequential work and `production-change-verification` before production-bound activation.
- Never place credential values in prompts, files, logs, model packets, or reports; use environment-variable names and protected paths only.
