<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Minecraft server-option parity

When the owner asks for every Minecraft server to appear in both ticket buttons and react roles, treat this as a **cross-surface parity change**, not two independent label edits:

1. Read the authoritative `mc_servers` roster first, using stable server IDs and current display names/order. Do not infer the roster from existing Discord options, historical labels, or panel cache.
2. Inspect the single live ticket-panel row and the target role-menu row/options. Back up complete pre-change JSON/rows before mutation.
3. Build one pinned parity candidate mapping each authoritative server ID to a ticket button and a role-menu option. Preserve unrelated entries, order, labels, emojis, and role options exactly unless the request explicitly includes cleanup.
4. Never invent or guess Discord role snowflakes. Existing role IDs must be proven by a live guild-role read; a database row containing an ID is not proof that the role exists or belongs to the configured guild. Creating missing roles is a separate external effect and requires explicit owner authority.
5. Resolve semantic aliases before constructing additions. Exact-label comparison is insufficient: `Wings of Berk`/`Wings Of Berk`, `Otherworld [Dungeons & Dragons]`/`OtherWorld [DND]`, and `FTB StoneBlock 4`/`Stone Block 4` may represent the same authoritative server. Build an explicit server-ID → existing-entry mapping, then append only genuinely absent servers. Never append a second entry and plan to clean it up later.
6. Validate both surfaces independently: ticket buttons against `normalizeButtonsForStorage` and Discord's component caps; role options against the role-menu style/mode and Discord's option/button caps. A candidate is blocked if any server lacks a proven role mapping. Append newly added role options at `max(existing sort_order)+1`; do not reuse a source-roster index or alter existing ordering.
7. If a candidate is rejected or a correction is needed, restore/rebuild from the immutable pre-change rollback artifact in one narrow transaction. Do not apply a successor candidate on top of a previously flawed candidate, or duplicate entries can accumulate.
8. Read back exact candidate equality before publish, then obtain independent read-only verification. Publish ticket and role-menu messages separately; verify each downstream message identity/read-back. Database acceptance never proves Discord visibility.

Session-specific parity evidence and field-mapping notes: `references/minecraft-server-option-parity.md`.
