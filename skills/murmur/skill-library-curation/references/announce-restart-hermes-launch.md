# Hermes launch for announced Pterodactyl windows

Use when launching `pterodactyl-game-server-ops` `scripts/announce_restart.py` from a Hermes session.

## One-call tool

Reuse the existing script. MUST NOT create a second orchestrator.

Owner-named 15-minute ladder is `--marks 15,10,5,3,2,1,0`. Default 15-minute schedule is that ladder.

Default and Venix skill trees are distinct copies. IF the owner says Venix must have the change, THEN copy the exact changed files into `/root/.hermes/profiles/venix/skills/...` and read both paths back.

## Launch so Hermes does not false-exit

MUST launch the script directly with `background=True` and `notify_on_complete=True`.

MUST NOT wrap it in `exec > logfile`. That steals Hermes’s stdout pipe; a long silent sleep then reports `exited (exit code None)` while the PID is still alive.

The script MUST heartbeat on stdout and write `/tmp/<id>-announce-window.log` plus `/tmp/<id>-announce-window.status.json`.

IF Hermes reports `exit code None`, THEN check PID + status file before reacting. MUST NOT relaunch — that duplicates player warnings.

## Stay-offline windows

`--signal stop` means save/flush, power stop, and stay offline. Do not start after T-0.

IF the owner switches a live window from restart to shutdown, THEN kill the old PID and launch only the remaining marks with `--signal stop`. Do not restart the full 15-minute ladder.

Isle of Berk live id is `a0b7f085` (not Wings of Berk `9d78d4e1`).

`pterodactyl-game-server-ops` is user-owned. Recommend `hermes curator adopt pterodactyl-game-server-ops` before a curator can patch that skill’s own workflow.
