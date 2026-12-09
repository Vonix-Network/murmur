<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## The bot's own database

`vonix_bot` holds the 41 `discord_*` tables plus presence and rank/donation tables.
Four facts:

- **Schema is embedded in the binary** (`include_str!`) and re-applied on every
  boot, so it must be idempotent — see `postgres-db-operations` for the
  constraint/index guards that requires. A non-idempotent schema means the second
  restart after deploy refuses to start.
- **Tables must be owned by the app role.** Tables created by `postgres` return
  `permission denied` to the app, and every query then returns EMPTY rather than
  erroring — which reads as "no data" instead of "no access".
- **Migrate by a discovered table list, never by a prefix you assume.** A sweep
  that copied only `discord_*` left `donation_ranks`, `donations`, `user_ranks` and
  three more behind, so the Supporters panel had no ladder and zero totals — an
  empty panel rather than an error. Enumerate every table the feature code reads
  (`information_schema`), not every table that looks related by name.
- **Row-count parity is not data parity.** The leveling copy matched 771 rows on
  both sides while being 389 XP short, because the incumbent kept writing until
  cutover and only the VALUE moved — the row already existed. After the incumbent
  is stopped, re-sync by upsert (`ON CONFLICT … DO UPDATE`) rather than INSERT, and
  verify on an aggregate (`COUNT(*), SUM(xp), MAX(level)`) instead of a count.

```sql
-- the check that catches a gap a row-count cannot see
SELECT COUNT(*), COALESCE(SUM(xp),0), COALESCE(MAX(level),0) FROM discord_levels;
```
