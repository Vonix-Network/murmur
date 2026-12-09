# Distinct default vs Venix skill copies

Use when the owner asks Venix to also have a host skill, script, or one-call tool.

## Rule

The default host skill tree and the Venix profile skill tree are **not the same inode**.

```text
/root/.hermes/skills/<category>/<name>/...
/root/.hermes/profiles/venix/skills/<category>/<name>/...
```

Editing the default copy does not update Venix.

IF the owner says Venix must also have the change, THEN copy the exact changed files into the Venix tree and read both paths back.

## One-call tools already exist

IF the owner asks to "make a tool" for token conservation and a host script already does the job, THEN reuse that script and sync the Venix copy.

MUST NOT create a second orchestrator or a one-session skill.

Known example: player-present announced windows already live in `pterodactyl-game-server-ops` `scripts/announce_restart.py`. The owner-named 15-minute ladder is `15,10,5,3,2,1,0` via `--marks`. Isle of Berk is live id `a0b7f085` (not Wings of Berk `9d78d4e1`).

## Protected owners

`pterodactyl-game-server-ops` and `venix-minecraft-ops` are currently user-owned. A curator cannot patch their announced-window cadence until:

```text
hermes curator adopt pterodactyl-game-server-ops
hermes curator adopt venix-minecraft-ops
```
