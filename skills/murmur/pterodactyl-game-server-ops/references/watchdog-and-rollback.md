# Watchdog and rollback

Treat `running → offline`, watchdog kill, hard restart, or player-reported rollback as separate evidence classes. Read fresh activity/log/crash signals and inspect save cadence before blaming a mod. `save-all flush` mitigates future unsaved windows; it cannot recover already lost state.

Any watchdog or auto-restart effect requires explicit owner authority, maintenance bypass/identity checks, player safety, crash-loop breaker, and post-start readiness. A persistent monitor is an external effect system and must be independently reviewed/configured; do not enable it from a prose recipe alone.

Detailed branches: `references/forge-crash-triage.md`, `references/minecraft-rollback-mitigation.md`, `references/player-reported-inventory-loss-no-crash.md`, and the verified monitor scripts/templates.
