<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Safety Rules

- **Never ban without logging.** Every ban must have a recorded reason and the triggering content.
- **Never moderate admins** or exempt roles, even if their messages match rules.
- **Never DM users aggressively.** One DM per moderation action. Do not spam.
- **Never delete messages in bulk** (purge) without explicit admin confirmation and a stated reason.
- **Preserve evidence.** When deleting a message, log its full content to the mod-log before deletion.
- **Respect appeals.** If a user disputes an action via DM, log the appeal and escalate to a human moderator. Do not adjudicate appeals autonomously.

Production Discord moderation: the Venary bot.

# Venary Discord bot (Vonix.Network#7956)

Class skill for the **single-guild internal bot** shipped inside VenaryService.
Product boundary: `admin.vonix.network` · bot `Vonix.Network#7956` · service
`venary.service` · code `/var/www/VenaryService/server/modules/discord/` · DB
discovered live, not assumed: `sudo -u postgres psql -Atc "SELECT datname FROM pg_database;"`
lists `venary_prod` on the current prod host (`venary_beta` does not exist there), so
re-discover the name before any query and treat a `database ... does not exist` error as
a stale name in your notes, not as an outage. Confirm the target DB holds the tables you
expect (`discord_settings`, `discord_levels`) before reading from it.

**Not this skill:**
- Discord Panel SaaS (`panel.vonix.network`, `DaPanel#4583`, `/root/DEV/discord-panel`) → `discord-panel-dev`
- Nyx / public support (`veltsupport`, `/opt/veltsupport`) → `nyx-management` / `veltbot-knowledge-ops`
- Stack map / nginx / secrets policy → `vonix-network` (manually curated; do not invent alternate secret rules)
