# Player-reported inventory loss when the server hasn't crashed

When players report items / containers / backpacks "disappearing" or "rolling back," the default operator instinct (and the instinct this skill teaches first) is **crash-rollback**: watchdog kill → vanilla autosave window → items written since last save are lost. That's the right first hypothesis only if there's an actual crash in the log.

When `list_files /crash-reports` is empty in the relevant window AND `stats.uptime` exceeds the time of the earliest complaint, **rollback is off the table**. Don't propose a `save-all flush` schedule as the fix — it solves a different problem and looks like you didn't read the evidence.

This bit us on Isle of Berk 2026-06-25: I led with a 90-second flush schedule. User pushed back ("no crashes since deadlock fix"). Then I pivoted to "Sophisticated Backpacks open-by-default griefing" based on a chat-log fragment about access settings. User pushed back again ("that's not the issue"). The third pass — actually reading the upstream source — found the real architecture-level bug class. Two wrong theories burned because I jumped to plausible patterns instead of triaging the actual surface.

## Triage workflow when crash-rollback is ruled out

Before reaching for any hypothesis:

1. **Confirm no crash in the window.** `uptime > (now - earliest_complaint_time)` AND no entries in `/crash-reports` modified in that window. If both hold, rollback is impossible.
2. **Read the chat log for player narrative.** `grep -iE "<.*> .*<item-type>|<.*> .*disappear|<.*> .*lost|<.*> .*gone"` over recent log files. Players self-explain more than you'd expect — backpack access settings, mods being open to others, "I put it in this chest and now it's gone." This tells you whether it's mechanics ignorance, griefing, or genuine corruption.
3. **Identify the storage system being lost.** Vanilla containers (chests, shulkers) almost never lose data without a crash. Mod-added storage with a side-table (UUID-keyed external storage, capability-backed containers, virtual-inventory systems) is where you look. Sophisticated Backpacks/Storage, Functional Storage drawers with hidden state, Iron Chests with NBT mod compat, etc.
4. **Enumerate the mod's "delete" paths.** Clone the upstream source at the matching version tag (see `forge-mod-maintenance-fork` skill — "the lucky-find rule"). `grep -rn "remove\|delete\|clear\|wipe" src/main/java`. Most mods have 3-5 legitimate places they delete data; the bug is usually one of them firing on the wrong condition.
5. **Map admin commands and config flags.** `/sbpremovenonplayer`-style admin sweep commands and config-driven periodic cleanups are routinely the culprit. Ask the operator: who has admin perms, what scheduled tasks run, what config defaults were left at upstream values.

## Hypothesis-burn discipline

You get maybe 1-2 wrong theories before the user stops trusting your diagnosis. The cost of a wrong theory isn't "we wasted a turn" — it's the operator now suspecting your next theory too. Tactics:

- **Lead with the question, not the conclusion.** "What's your current read?" / "What have you already ruled out?" before proposing fix #3. The user almost always knows something you haven't surfaced.
- **Quote the literal evidence.** When you point at a chat-log fragment or stack frame, paste it. Don't paraphrase. The user can spot whether you're inferring or reading.
- **Mark inferences as inferences.** "Players self-report `<JurassicSoul> btw you gotta fix your backpack` — sounds like griefing-via-open-by-default, but I haven't verified the mod's config exposes that toggle yet." Not "this is access-control griefing."
- **Don't make the next theory a sibling of the previous one.** If "crash-rollback" was wrong, your next pitch shouldn't be another save-pipeline theory. Jump to a different layer (mechanics, config, mod-internal corruption).

## Source-grep beats decompile for diagnostics

Even when a mod is shipped under All-Rights-Reserved (no redistribution allowed), most authors keep the **source public on GitHub** — the ARR license restricts redistributing the bytecode, not reading the code. Sophisticated Backpacks, Sophisticated Core, Sophisticated Storage are all on `github.com/P3pp3rF1y/*`.

Workflow:

```bash
git clone --filter=blob:none --no-checkout https://github.com/<author>/<repo>.git
cd <repo>
git branch -r | grep <mc-version>         # find the right branch
git checkout <mc-version-branch>
grep -E "version" gradle.properties        # confirm version matches prod
```

Then enumerate the delete paths:

```bash
grep -rnE "remove[A-Z]\w+|delete[A-Z]\w+|clearContent|wipe" src/main/java
```

This finished in ~5 min on the Berk SBP investigation; Vineflower would have taken ~30 min and produced strictly worse output (SRG names, type-info losses per the `vineflower-type-info-losses-on-decompiled-forge-mods` reference).

Decompile is only the right move when:
- Upstream source genuinely doesn't exist (Modrinth page has no `source_url`, no git repo found anywhere).
- You suspect the deployed jar differs from any tagged source (e.g. operator-patched, prerelease build).
- The user explicitly wants it because they're suspicious of the source/binary correspondence.

For anything else, source first.

## See also

- `forge-mod-maintenance-fork` skill — "the lucky-find rule" for finding the right upstream commit.
- `references/forge-crash-triage.md` (sibling reference) — the correct workflow when there IS a crash.
- `references/minecraft-rollback-mitigation.md` (sibling reference) — `save-all flush` schedules for the real rollback case.
