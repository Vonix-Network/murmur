# Moderation and permissions

Use for bans, pardon, whitelist/op changes, LuckPerms groups/prefixes, or player-state remediation. Pin player identity (UUID preferred), server/panel, scope, and exact intended effect. Require owner/action authority and fresh read-back; never infer a permission change from a console echo alone.

For player data repair, stop the server when required, create a local and server-side backup before overwrite, verify the target UUID, and read back the file/state. Keep moderation effects and irreversible/destructive cleanup separate.

Detailed branches: `references/luckperms-fleet-configuration.md`, `references/neruina-suspended-player-tick.md`, `references/moderation-actions-pardon-ban-op-whitelist.md`, and `scripts/lp_export_verify.py`.
