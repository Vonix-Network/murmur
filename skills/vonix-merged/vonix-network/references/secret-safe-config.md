# Secret-safe configuration

Treat `/etc/venary.env`, Venary `data/config.json` and backups, `.env`, `.pem`, `.key`, `.p12`, `.pgpass`, cloud credentials, PATs, bot tokens, and signed URLs as protected. Do not `cat`, grep, echo, print, persist, or transmit their values. Do not put a secret in argv or a shell command authored into the transcript.

For a specific safe key, use a bounded structural accessor that emits only the requested non-secret value or a boolean/key name. For edits: inspect policy/AGENTS first, make a verified backup, mutate only the named key atomically, and read back safe metadata. For provisioning, use the approved vault/generate-in-place wrapper and expose only a handle/env-name reference.

If a value leaks, stop and report the credential kind/path without the value; rotate before completion. Detailed branches: `references/trust-gate-safe-edits.md`, `references/secret-provisioning-patterns.md`, `references/postgres-without-secrets.md`, and `references/discovering-the-live-db-name-without-reading-secrets.md`.
