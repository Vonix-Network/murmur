# VG overnight wave-tracker workflow (`/root/vg-overnight/`)

Every VG feature/fix wave (Z1, AA1, BB1, and every prior W-/X-/Y-wave) is
dispatched, tracked, and closed through a common orchestration layer under
`/root/vg-overnight/`. Sessions receiving a dispatched prompt (typically as
`dispatched-prompts/<WAVE>.txt`) MUST use this layer to report progress —
otherwise the outer supervisor loses visibility into what a subagent did.

This reference documents the layout, the CLI, and the pitfalls that bite
every session that tries the tracker for the first time.

## Layout

```
/root/vg-overnight/
├── vg_wave_status.py          # the CLI (invoked as `python3 vg_wave_status.py <subcommand>`)
├── plans/
│   └── <WAVE>.json            # array of {id: "T1", title: "..."} task rows for each wave
├── dispatched-prompts/
│   └── <WAVE>.txt             # the exact prompt handed to the subagent
├── status/                    # per-wave JSON state files written by the CLI
├── active-waves.json          # supervisor's view of currently-dispatched waves
└── last-state.json            # supervisor bookkeeping
```

`plans/<WAVE>.json` is authored by the supervisor before dispatch. Format:

```json
[
  {"id": "T1", "title": "Enumerate all 6 new GuardianConfig(...) sites in ConfigLoader.java"},
  {"id": "T2", "title": "Thread work.rollback() safely at each site"},
  ...
]
```

## CLI subcommands (from `--help`)

`{init, start, complete, skip, note, heartbeat, show, resume-context, list}`

### `init` — first call, once per wave

```bash
python3 /root/vg-overnight/vg_wave_status.py init <WAVE> \
    --plan-json /root/vg-overnight/plans/<WAVE>.json \
    --worktree /tmp/vg-<wave>-wt \
    --branch feature/v<VER>-<WAVE>-<slug>
```

Loads the task list from the plan JSON and writes an initial status file.
Prints `initialized wave '<WAVE>' with N tasks`.

### `start <WAVE> <Tn>` and `complete <WAVE> <Tn>`

```bash
python3 /root/vg-overnight/vg_wave_status.py start BB1-configloader-rollback T1
python3 /root/vg-overnight/vg_wave_status.py complete BB1-configloader-rollback T1
```

Both accept an optional `--note "<short note>"` INLINE on the `complete`
subcommand. **NOT accepted on `heartbeat`**. See pitfalls.

### `note <WAVE> <text>` — free-form progress note

```bash
python3 /root/vg-overnight/vg_wave_status.py note BB1-configloader-rollback \
    "T9 core:build 912 tests 1 failed pre-existing flake unrelated to BB1"
```

Positional args: `wave` then `text`. NOT `--note`.

### `heartbeat <WAVE>` — liveness ping

```bash
python3 /root/vg-overnight/vg_wave_status.py heartbeat BB1-configloader-rollback
```

Takes ONLY the wave name. No `--note`, no text. Prints `beat`.

### `show <WAVE>` — dump full state

Emits the full task list + event log as JSON. Use at wave-close to sanity
check that every Tn is `complete`.

## Pitfalls that cost 15 minutes each time

1. **`heartbeat` and `complete` do NOT accept `--note`**. Passing
   `heartbeat BB1 --note "text"` fails with
   `error: unrecognized arguments: --note text`. Use the separate `note`
   subcommand instead:
   ```bash
   python3 vg_wave_status.py note <WAVE> "text"
   python3 vg_wave_status.py heartbeat <WAVE>
   ```
   (`complete` DOES accept `--note "text"` for a per-task closing note.)

2. **`note` text is a positional arg, not `--note`**. If you write
   `note BB1 --note "text"` it fails the same way. Correct form:
   `note BB1 "text"`.

3. **Colons and parens in note text break argparse when unquoted**.
   `note BB1 "core:build 912 tests (1 failed)"` — the shell handles the
   quoting, argparse takes the whole string. But if you concatenate a
   phrase like `queueLookup_filters_pending_queue_snapshot — PRE-EXISTING FLAKE`
   with unquoted em-dashes/colons, it will parse fine only if quoted. Keep
   notes ASCII-clean and single-quoted-safe.

4. **`vg_wave_status` is not on PATH.** The dispatched prompt says
   `vg_wave_status init …` as if it were a binary, but there is no such
   binary. You must invoke via `python3 /root/vg-overnight/vg_wave_status.py`.
   Both the dispatched prompt and this reference use the shortened form for
   readability, but the actual command is `python3 <path>/vg_wave_status.py`.

5. **The worktree lives at `/tmp/vg-<wave>-wt`, not inside the repo.**
   Create it from `/root/DEV/VonixGuardian` with:
   ```bash
   cd /root/DEV/VonixGuardian
   git worktree add -b feature/v<VER>-<WAVE>-<slug> /tmp/vg-<wave>-wt feature/v1.3.0-integration
   cd /tmp/vg-<wave>-wt
   ```
   Then `init` the tracker AFTER the worktree is in place, so
   `--worktree /tmp/vg-<wave>-wt` points to a real path.

## Canonical progression through a wave

```bash
# Boot
cd /root/DEV/VonixGuardian
git worktree add -b feature/v1.3.5-<WAVE>-<slug> /tmp/vg-<wave>-wt feature/v1.3.0-integration
cd /tmp/vg-<wave>-wt
python3 /root/vg-overnight/vg_wave_status.py init <WAVE> \
    --plan-json /root/vg-overnight/plans/<WAVE>.json \
    --worktree /tmp/vg-<wave>-wt \
    --branch feature/v1.3.5-<WAVE>-<slug>

# Per task Tn
python3 /root/vg-overnight/vg_wave_status.py start <WAVE> Tn
# ... do the work ...
python3 /root/vg-overnight/vg_wave_status.py complete <WAVE> Tn --note "one-line closure"

# Free-form note when something surprising happens
python3 /root/vg-overnight/vg_wave_status.py note <WAVE> "context text"

# Liveness beat during long builds
python3 /root/vg-overnight/vg_wave_status.py heartbeat <WAVE>

# Wave close — sanity check every task complete
python3 /root/vg-overnight/vg_wave_status.py show <WAVE> | tail -30
```

## Interaction with the release pipeline

- Tracker DOES NOT commit, tag, push, or deploy. Those are always the
  supervisor's responsibility (or a later dedicated wave). The dispatched
  prompt explicitly says "DO NOT git commit until every tracker task
  complete. Do NOT tag/push/deploy" — respect that.
- The final commit lands on the wave-branch inside the worktree after
  `complete Tn` on the LAST task. Standard commit message shape is
  `feat(v<VER> <WAVE>): <headline> + <secondary items>` with the wave ID
  in parentheses so the merge commit can back-reference it.
- `dist/` artifact staging is done by a separate release-state
  verification pass (see `vg-release-state-verification.md`), not by the
  wave subagent.
