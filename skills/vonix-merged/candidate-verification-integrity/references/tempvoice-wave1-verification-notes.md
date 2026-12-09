# TempVoice Wave 1 verification notes

This review found a useful reusable distinction for Discord room-management candidates:

## Mutation audit matrix

Inspect all Discord side-effect entry points, not only interaction callbacks:

- producer/create: channel creation, inherited overwrites, bot identity fallback, member move, tracking insert, panel send, optional companion thread;
- interaction: persisted owner lookup, fetched channel guild binding, permission mutation, ACL persistence, disconnect/kick/mute, modal updates, delete;
- admin/API: interface publish, settings persistence, force-delete;
- lifecycle: voice-state cleanup, reconcile, vanished/empty channel handling, companion-thread cleanup.

Every path should be checked for actor/resource guild binding before mutation. A secure interaction handler does not make admin and lifecycle helpers safe automatically.

## Partial-failure cases to test

For each Discord-plus-database operation, exercise:

1. Discord API failure before DB write;
2. DB failure after Discord success;
3. mid-batch failure;
4. disconnect/mute failure after ACL success;
5. rollback failure;
6. cleanup deletion failure.

Responses must not claim success when the relevant Discord mutation failed. Cleanup must define whether tracking is retained for retry or intentionally dropped as an orphan, and surface that state.

## Permission overwrite proof

In discord.js 14, `permissionOverwrites.edit(target, options)` merges options with the cached overwrite; `true` allows, `false` denies, and `null` removes only the named managed bit. This is appropriate for successful unban reconciliation, but null-based rollback is not an exact rollback: it clears those bits rather than restoring their prior allow/deny values. Tests should inspect the exact resulting managed bits when feasible, not merely that `edit()` was called.

## Architecture and cost lessons

- A cached overwrite read immediately before ban is not a durable unban baseline; persist the TempVoice-managed baseline or use a deterministic overlay model. A later unban read sees the ban state, not the pre-ban state.
- Prefer a desired-state/reconciliation model with serialized per-room operations before adding further waves. Reconciliation should repair permission, ACL, metadata, panel, and companion-thread drift, not only delete empty rooms.
- Keep room moderation room-scoped: Discord `VoiceState.setMute()` is guild-wide and may persist after departure. Prefer a room-local `Speak` deny overlay or explicitly track/undo server mute; avoid unnecessary owner `MoveMembers`/`MuteMembers` permissions.
- Route all deletion entry points through one retry-safe primitive; preserve tracking on transient fetch/delete failures and distinguish vanished channels from API errors.
- Use Luna/Codex for implementation and routine review. Reserve Sol/Opus for one narrow architecture opinion or genuinely high-risk/disputed independent verification; do not repeat premium review after every small repair.

## Evidence boundary

Unit and contract tests can prove payload shape, routing, and control flow only. They cannot prove live Discord appearance, resolved permissions, actual interaction delivery, production guild isolation, or cleanup behavior. Report those as unavailable live evidence unless a live read-only probe or authorized test guild proves them.
