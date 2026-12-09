# Sidecar invocation contract

Load only when a named sidecar will be invoked or installed.

## Candidate response (sidecar → Hermes)

```json
{
  "status": "candidate_complete|blocked|failed",
  "sidecar": "<name>",
  "pin_id": "<pin>",
  "artifact": "/opt/sidecars/<name>/data/<job>.json",
  "sha256": "sha256:...",
  "commands": [{"cmd": "...", "exit": 0}],
  "assumptions": [],
  "unresolved": [],
  "side_effects": []
}
```

Hermes re-reads `artifact` and runs fresh gates. Sidecar status is not acceptance.

## Hard deny list (any one is STOP)

- `/root` or `/root/.hermes` bind-mount
- Docker socket (`/var/run/docker.sock`)
- host network, privileged, host PID/IPC, device mounts
- panel-mcp, KEK, Stripe, Hermes secrets, live env files
- second Discord/Slack gateway
- CrewAI / LangGraph as orchestrator
- `hermes gateway restart` from a sidecar
- mutating `/root/.hermes/config.yaml`

## Layout

```text
/opt/sidecars/<name>/
  app/     # unpacked upstream at pinned version
  venv/    # optional isolated python
  data/    # job artifacts only
```

Root-owned dirs. No shared secret directory. Loopback binds only.

## Install gate (future successor pin)

Required before any Phase C package:

- exact upstream URL + version or image digest
- peak disk estimate and `df -BG /` before
- predicted free after peak ≥ 9 GiB
- ports, privileges, rollback
- Sol read-only review of that pin
