# TempVoice interactive-surface review notes

This session exposed a reusable review pattern for Venary TempVoice changes:

- A Discord voice channel can expose an integrated text-chat `send()` surface through discord.js, but that must be verified against the installed library/API shape rather than assumed from channel naming.
- The creation path must be checked end-to-end: channel creation, inherited category overwrites, explicit bot overwrite, bot identity fallback, panel send, database tracking, optional companion-thread creation, and empty-room cleanup.
- A rendered button, modal, or select is incomplete until its `customId` is registered with the bot interaction dispatcher; verify every component family, not only buttons.
- Room-management controls must distinguish room-scoped ACL actions from server-wide moderation. A room ban should persist a deny ACL, deny `ViewChannel`/`Connect`/`Speak`, disconnect an active target, protect the owner from self-management, and provide an explicit unban path.
- Validate component layout against Discord limits (no more than five action rows and five buttons per row), and keep destructive/member-management actions separate from ordinary room toggles.
- Owner actions should use persisted `channel_id` + `owner_user_id` state, fetch the live channel, validate the guild boundary, then perform bounded mutations and update tracking rows.
- Repair passes must preserve existing optional behavior (here, static companion-thread creation and `thread_id` tracking) unless removal is explicitly part of scope.
- Mock-only tests can prove payload shape and control flow. They do not prove Discord-side appearance, resolved permissions, successful button/modal interaction, or cleanup in the live guild.
- After each material candidate change, invalidate prior verifier evidence and rerun syntax, focused tests, full tests, diff checks, and a fresh independent review against the exact current tree.

## Acceptance-gate checklist

1. Producer creates the intended interactive surface.
2. Permission setup covers restrictive inherited ACLs and bot identity lookup fallbacks.
3. Delivery succeeds or failure is explicitly handled without false acceptance.
4. Every custom ID has a registered handler.
5. Authorization is persisted-state based and guild-scoped.
6. Mutations have response/error paths and update tracking state.
7. Existing companion surfaces and cleanup remain intact.
8. Live appearance, interaction, and cleanup are separately verified before production acceptance.
9. Bind persisted authorization to the fetched channel's guild/tenant before mutating; a matching channel ID and actor ID are insufficient.
10. Treat permission API + ACL persistence as a two-system transaction: test mid-batch and one-sided failures, explicit partial-result responses, and rollback/reconciliation. For unban, clear only TempVoice-managed bits with tri-state overwrite values; never delete the entire member overwrite.
11. Keep member-management selectors room-scoped in behavior: kick/mute/disconnect reject absent targets, while unban may operate on an absent target. Report failed movement/mute operations honestly.
12. Do not treat a cached overwrite read immediately before ban as a durable unban baseline; persist the TempVoice-managed baseline or use a deterministic overlay model. A later unban read sees the ban state, not the pre-ban state.
13. Treat room state as a desired-state/reconciliation problem before adding waves: lock/private/public overlays, ACLs, panel delivery, companion threads, and tracking must have one serialized, idempotent mutation primitive. Reconciliation should repair drift, not only delete empty rooms.
14. Keep room-scoped moderation room-scoped: Discord server mute (`VoiceState.setMute`) is guild-wide and can persist after the target leaves the room. Prefer a room-local `Speak` deny overlay or explicitly track and undo server mute on departure/cleanup; avoid granting owners unnecessary `MoveMembers`/`MuteMembers` permissions.
15. Route every deletion entry point—owner panel, admin API, empty cleanup, and reconciliation—through the same retry-safe primitive. Preserve tracking on Discord fetch/delete failure, clean companion threads in defined order, and distinguish transient fetch failure from a genuinely vanished channel.
16. Serialize per-room operations and acknowledge long multi-member operations before mutation. Define ownership departure/transfer/delete invariants before exposing co-owner or transfer controls.
