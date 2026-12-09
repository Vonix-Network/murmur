# Isolated external-memory canary setup

Use this reference when preparing a local Memory OS, OpenViking, or similar external project-memory canary for Hermes.

## Boundary

- Keep Hermes native memory, project profiles, skills, acceptance, routing, and effect authority as the control plane.
- Do not run a vendor `setup.sh` blindly. Inspect it first; if it defaults to `~/.hermes`, cron, gateway hooks, Docker startup, or automatic transcript capture, replace it with explicit sidecar-owned commands.
- Use an isolated root such as `/opt/sidecars/<name>/{app,venv,data}`. Do not bind-mount `/root`, live Hermes homes, credentials, Docker sockets, host namespaces, or production paths.
- Prepare a candidate and independent read-only review before starting containers, enabling hooks, or changing live skills/configuration.

## Static preflight

1. Pin the upstream repository commit and inspect license, dependency files, compose files, setup scripts, hooks, writers, automatic recall, and tool registration.
2. Record disk headroom before and after installation. Fail closed if the sidecar would violate the available-space floor.
3. Require explicit database/config paths. For Memory OS-style scripts, pass `--state-db` and `--memory-db`; never rely on defaults that resolve to `~/.hermes`.
4. Render Compose without starting it. Require no host ports, Docker socket, privileged/host namespace settings, live-Hermes mounts, or bind paths outside the sidecar root. Prefer internal networks and sidecar-owned bind storage.
5. Keep external embedding credentials absent until a separate approved route exists. Treat vector ingestion as a separate gate from offline file/SQLite seeding.

## Reproducible install and seed

- Resolve ranged Python dependencies first, then install a hash-checked lock. Pip requirement hashes use `--hash=sha256:<digest>`; an equals sign is invalid.
- Run `pip check`, import smoke, and a vulnerability audit against the installed environment. Keep the audit cache inside the sidecar or remove temporary caches that contain symlinks outside the isolation root.
- Seed only curated, sanitized documents with project namespace, kind, source path/URL, source revision or digest, truth label, verification date, and version scope.
- Keep adversarial fixtures outside the ingest root. Scan the actual ingest root for secret-like content, traversal markers, and untrusted instruction patterns before indexing.
- For a SQLite/FTS fallback, use an idempotent helper with an explicit sidecar DB guard, `INSERT OR IGNORE`, provenance in content/tags when the schema lacks provenance columns, and an FTS rebuild/read-back. Do not call this vector/provider ingestion.

## Verification boundary

- Parent checks are necessary but do not replace independent verification.
- The verifier must pin the exact candidate, recheck artifact hashes, rerun read-only gates, and distinguish `STATIC_EVIDENCE_COMPLETE`, `DEFECT_FOUND`, and `EVIDENCE_BLOCKED`.
- If the independent sandbox cannot inspect a required boundary (for example, Docker API/container state), preserve `EVIDENCE_BLOCKED`; a successful parent `docker ps`, service state, or worker report does not close that independent gate.
- A route probe proves transport only. Prove the verifier's actual route from launcher/transcript metadata; model self-report is not route evidence.

## Skill ownership rule

Keep executable safety, routing, acceptance, verification, credentials, deployment, and exact operational procedures in Hermes skills. Move only sanitized project explanations, architecture maps, version matrices, decisions, historical pointers, and evidence navigation into external memory. Do not delete project skills merely because their context is now searchable.

## Reusable artifacts

Keep the setup pin, source manifest, dependency locks, seed manifest, offline seed helper, Compose overlay, independent verdict, and final handoff as separate read-back artifacts. Any material candidate change creates a successor pin and invalidates the prior verifier result.
