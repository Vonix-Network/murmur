# Player-reports-item-loss diagnosis — ground in mod architecture FIRST

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

When a player reports "my items disappeared" / "my backpack is empty" / "the chest ate my stuff", do NOT start from the symptom narrative (timing relative to restart, chat snippets, who-was-near, "is it the rollback?"). The plausible-sounding causes that pattern-match symptom → "rollback because of the deadlock crash" or symptom → "PvP griefing because the mod ships open-by-default" will burn the user's time when the actual bug is in the mod's data model.

**Workflow that holds:**

1. **Confirm or deny the rollback hypothesis FIRST with one tool call.** `get_server_utilization` → `attributes.uptime` (seconds). Compute `now - oldest_recent_crash_mtime` from `/crash-reports`. If `uptime > delta`, NO restart happened during the reported window → rollback is impossible, the items were lost while the JVM was running. Skip ahead to step 3. **Do not pitch the user a rollback theory and a `save-all flush` schedule before checking uptime.**
2. **Confirm or deny the user's correction directly.** If the user says "there have been no crashes since [date]," check `/crash-reports` mtime against that claim before pivoting. Don't pivot to a second theory until the first is actually ruled out.
3. **Identify the mod that owns the item / inventory / container in question.** Storage-mod bugs cluster on a small number of mods: Sophisticated Backpacks, Iron Chests, Carry On, Travelers Backpack, FTB Quests reward inventories, etc. The bug class is usually a quirk of THAT mod's serialization model, not a vanilla data-loss event.
4. **Read the mod's source for its inventory persistence model BEFORE proposing a fix.** Many storage mods use externalised inventories — the item carries a UUID / handle, contents live in a level-save singleton. Stripping the handle (dedup, capability invalidation, jar-in-jar version skew) looks identical to "items disappeared." This is the most common false-positive-as-rollback bug class. Example: Sophisticated Backpacks UUID detachment — see `forge-mod-maintenance-fork` references/sophisticated-backpacks-uuid-detachment.md.
5. Only AFTER source-grounded hypothesis ranking, look at log/chat evidence to narrow which path fired. Symptom evidence is for triangulating between mechanistic hypotheses, not for forming them.

The wrong order — symptom → guess at cause → propose fix — burns user time and credibility. The right order — uptime check → mod identification → source read → symptom triangulation — gives the user something testable.
