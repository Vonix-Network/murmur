# Troubleshooting — symptom, cause, check

| Symptom | Cause | Check |
|---|---|---|
| Nothing spoken after reload | no user activation; empty voice list | `__speechLog()` → `not-allowed` / `blocked`; a click replays it |
| Voice repeats old agent reports | boot-time `refreshAgents()` re-announced; seen-set was memory-only | `localStorage['jarvis.seenReports']` |
| Space bar feels dead | whisper decode blocked the main thread | `whisperSTT.status.state`; the worker must be in use |
| First Space press takes ~12 s | model not prewarmed | boot warms it 1.5 s after load |
| `401` on curl | token guard | send `X-Jarvis-Token: $(cat .cache/token)` |
| `421 host not allowed` | Host/Origin allowlist (rebinding defence) | use `127.0.0.1:8817`, not a hostname |
| Graph canvas blank | painted while its pane was hidden (1×1) | `__graph.resize()` runs on tab switch |
| Graph is a blob | 4,500 nodes at once | depth dropdown, folder/file/type chips |
| Rings mode is a tiny dot cluster | physics ran on a radial seed | `step()` must return early for `rings` |
| Agent spawn refused | `agents.maxConcurrent` reached | stop one; the error names the count |
| Agent "finished" with no report | worker crashed, or stdout shape changed | `.cache/agents/<id>.jsonl` tail |
| Stopped agent still burning CPU | `child.kill()` only kills the launcher | verify the `taskkill /T /F` path |
| Session looks truncated | `brain.historyTurns` (10) trims what the brain sees | `.cache/sessions/main.json` |

## Not bugs
- "microphone unavailable: Permission denied" in an automation browser.
- `index trimmed` in the graph stats — the 4,500 node cap is real.
- A 500 from `/api/agents/spawn` when the fleet is full (client error surfaced as 500).
- `speechSynthesis.speaking === false` immediately after `speak()` in a headless context with no
  audio device.

## `Unknown toolsets: <name>` in an agent or session log

The toolset resolves **per profile**, and two separate things produce that warning: the plugin is not installed
under that profile's `plugins/` dir (a config edit installs nothing), or the toolset is named in that profile's
`platform_toolsets` while the plugin is absent there.

Settle it with three reads before touching code: does `<home>/profiles/<name>/plugins/<plugin>/` exist;
`hermes -p <name> plugins list --plain | grep <plugin>`; `hermes -p <name> tools list` (only the *Plugin
toolsets* half proves registration). The usual cause is a sweep that added one toolset to every platform block
of a profile whose plugin dir never received the files — back the config up, drop the phantom plugin entry and
the toolset references from that profile, and leave the profile that genuinely serves the plugin alone. Agents
here run as `venix` while Jarvis is `jarvis`, so the two profiles' plugin and toolset lists are deliberately
different — do not "align" them.

## Verification habits that caught real bugs here
- Instrument instead of guessing: wrap `CanvasRenderingContext2D.prototype.arc` to count draws and
  read `getImageData` to measure the painted bounding box — that is how both the "off-centre blob"
  and the "blank canvas" were found.
- Hash prompt prefixes to prove cache stability.
- Time the decode from inside the page and probe the main thread *during* it: a 5 s CDP timeout is
  itself the measurement.
