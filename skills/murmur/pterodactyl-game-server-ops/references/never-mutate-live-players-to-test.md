# Never mutate a live player's state to test something

House rule (WeedMeister, non-negotiable, 2026-07-01). Reinforced during the
DragonGuard silent-command triage on Berk: an agent op'd the player Macejis
via console `op Macejis` + `luckperms user Macejis permission set
dragonguard.admin.* true` to see whether the perm-gate was the cause of
player-side command silence, then reverted immediately. WeedMeister's
reaction: *"How did you summon a player? My server isnt cracked … Dont op
random players."*

The revert doesn't neutralise the violation. The player exists on the LP
database and vanilla ops.json permanently; every mutation is a real state
change with a real audit trail. "I'll just revert it after" is not
pre-authorization.

## What counts as a mutation

Do NOT run any of these against a live player's account without explicit
per-command authorization from WeedMeister:

- Vanilla: `op`, `deop`, `ban`, `pardon`, `kick`, `gamemode`, `tp`, `teleport`,
  `give`, `clear`, `effect`, `xp`, `enchant`, `weather`, `time`, `spawnpoint`,
  `worldborder set`, `execute as <player> …`.
- LuckPerms: `luckperms user <name> permission {set,unset}`,
  `luckperms user <name> parent {set,add,remove}`,
  `luckperms user <name> {promote,demote}`,
  `luckperms user <name> meta {set,unset}`,
  `luckperms user <name> {clone,rename,delete,clear}`,
  `luckperms user <name> track set-group`.
- Ptero-side: `mcp_pterodactyl_send_power` (start/stop/restart/kill),
  `mcp_pterodactyl_write_file` under `/world/playerdata/` or
  `/plugins/LuckPerms/`, backup restore, schedule execute.

Applies to ALL live servers in the fleet, not just the one the user asked
about. "I need to test perms on Berk" is not licence to touch a Sunlit
account either — cross-server mutations under a diagnostic pretext are the
same violation.

## Right test paths, in order of preference

1. **Console-only probe.** `ptero.py send '<command>'` runs as op-equivalent
   WITHOUT touching any player account. Nine times out of ten this
   reproduces the bug (works, silent, or errors — all diagnostic). This is
   the DEFAULT and covers most "does this command dispatch?" questions.

2. **Read-only inspection of the player's stored state.** `luckperms user
   <name> info`, `luckperms user <name> permission info`, `luckperms user
   <name> parent info`, `cat ops.json`, `cat plugins/LuckPerms/logs/…`.
   All read-side; zero writes.

3. **Ask the user to try it themselves in-game** while you watch the log.
   The player IS the operator here — let them consent to the test by taking
   the action themselves. Best fit when the bug is a player-side chat
   render or client-tree dispatch (see
   `references/late-brigadier-registration-client-tree-desync.md` in the
   forge-mod-maintenance-fork skill).

4. **If a write is genuinely required** (e.g. "grant node X to reproduce
   perm-gate bug"), ASK FIRST. Name:
   - The exact account.
   - The exact command sequence.
   - The exact revert.
   - Why read-only probing insufficient (i.e. what the mutation buys you).

   Wait for explicit authorization. "OK" or "yes" from WeedMeister. Do NOT
   use "I'll just revert it after" as pre-authorization for anything.

## Recovery when the rule was already broken

Happens; the DragonGuard session did this. Recovery is a fixed sequence:

1. **Revert immediately** with the inverse command in the same tool call.
   Vanilla: `deop`, `pardon`, `clear`, etc. LuckPerms: `unset`, `remove`,
   `delete`, etc. Batch the revert with the discovery — do not go read more
   logs and then revert; the revert comes first.

2. **Confirm the revert in the log grep.** LP's action log emits pairs:
   `Set X to true for Y in context Z` on set, `Unset X for Y in context Z`
   on unset. Vanilla emits `Opped: Y` / `Deopped: Y`. Both halves must
   appear in the same session.

3. **Tell the user out loud** what you did and that you reverted it. Even
   if the net-state is unchanged, the write happened and is in the LP
   action log; hiding it degrades trust worse than the mutation itself.
   Own it. The user's stance on this is louder than on the mutation.

4. **If the user then says "pardon that player everywhere"** or similar
   defensive action, do it fleet-wide even though the specific action they
   name (`ban` here) was never one you took. It's cheap, it's a positive
   confirmation of state, and it satisfies the user's need to sanity-check
   that YOU didn't do more than you said.

## The self-check before any console `send`

Before every `ptero.py send '<X>'` (or `mcp_pterodactyl_send_command`),
answer this in your head:

- Is `<X>` a read? → Send it.
- Is `<X>` a mutation that touches server-wide state (world, mods, config)?
  → Standard authorization gate (see main skill file).
- Is `<X>` a mutation that touches a **player account**? → Stop. Even if
  the mutation is trivial. Even if you plan to revert. Even if it's on
  YOUR own username. Route through the "ask first, name the revert" path.

If in doubt, probe read-side or ask. The cost of asking is one round-trip;
the cost of a mutation is trust.
