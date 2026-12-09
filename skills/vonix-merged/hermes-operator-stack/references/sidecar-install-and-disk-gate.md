# Admin sidecar install gate

Use on System Hermes Admin when the owner asks to install Letta, Honcho, Crawl4AI, Agent Zero, OpenHands, or Firecrawl Compose.

Sol 2026-08-18 (`ACCEPT_WITH_CHANGES` on `ADMIN-SIDECAR-20260818-P1`): **install none** until a successor pin has exact upstream identity, version/digest, peak disk, ports, privileges, data paths, and rollback.

## Disk floor

- Stop if free would drop below **8 GiB**.
- Require predicted free after peak ≥ **9 GiB** (1 GiB margin).
- 13 GiB free / 91% used is **not** enough headroom to guess even Honcho.

Load `vps-disk-cleanup` for reclaim. Mass delete is a separate owner path-level approval.

## Isolation (when a future pin allows install)

`/opt/sidecars/<name>/{app,venv,data}` only. No `/root` mount, Hermes secrets, panel-mcp, KEK, Stripe, Docker socket, host network, privileged, host PID/IPC, devices. No second Discord gateway. No CrewAI/LangGraph orchestrator.

Hermes stays the only privileged operator. Sidecars return candidates. Load `sidecar-orchestration`.

Firecrawl Compose (API + workers + Playwright + Redis + RabbitMQ + Postgres) is out of scope as a free extract fix. Prefer `http-extract` + explicit `jina_extract`.
