# Voice worker runtime (`nyx-voice.service`)

The voice path is **two processes on the same host**, not one, and they are separate restart domains.

| Unit | Role | Loopback port |
|---|---|---|
| `nyx.service` | gateway + control plane; the ONLY process that issues Update Voice State | `3198` (control), `3199` (MCP, owned by venary) |
| `nyx-voice.service` | voice worker: receive → VAD → STT → pooled `/chat` → TTS → playback | `3197` (session handoff) |

## Topology rules

- Restarting `/opt/nyx` code restarts **both**. Restarting the gateway alone leaves the worker on old code and the old handoff contract.
- **Never reuse `3199`.** It is the MCP listener; a voice worker bound there either fails to bind (then restarts in a loop under `Restart=on-failure`) or wins the port and the gateway's MCP client starts 404ing against the voice server.
- The gateway POSTs the six `ConnectionInfo` fields to `POST /voice/session` on `3197` with `X-Nyx-Voice-Secret` and `X-Nyx-Voice-Action`. A missing secret must refuse the handoff, never downgrade it.
- Credentials live in the protected env files by name only (`NYX_VOICE_SECRET`, `NYX_CONTROL_KEY`, `GROQ_API_KEY`, `ELEVENLABS_API_KEY`). The worker fails closed before binding when any required one is absent.

## Readiness markers, in order

```text
gateway: voice session handed to the sidecar guild=… channel=…
worker:  joined the voice channel guild=… channel=…
worker:  songbird connected channel_id=… ssrc=…
```

If the first appears without the others, the handoff succeeded and the **worker** failed — check the worker unit, not the gateway. If the first is absent, the gateway never assembled a session (guild/channel config or the voice token), and the worker is irrelevant.

## `libopus0` is a runtime dependency of the worker only

The worker links `libopus.so.0` dynamically (via `opus2`/songbird). The gateway binary has no such dependency. A host that builds cleanly still fails the worker at **exec** time:

```text
/opt/nyx/bin/nyx-voice: error while loading shared libraries: libopus.so.0
```

which presents as "the service will not start after a successful deploy".

```bash
ldd /opt/nyx/bin/nyx-voice | grep 'not found' || echo deps_ok
apt-get install -y --no-install-recommends libopus0   # provides libopus.so.0
ldd /opt/nyx/bin/nyx-voice | grep 'not found' || echo deps_ok
```

Run that `ldd` **before** installing the unit, and treat the package as a documented deploy prerequisite rather than a code defect discovered afterwards. Do not install codec packages on the gateway's account.

## Reading a voice round back from the journal

One line per round carries the entire latency budget:

```text
round complete speakers=N transcribed=N empty=N segments=N chat_calls=N \
  stt_ms=… chat_ms=… spoke_ms=… failures=N complete=bool
```

- `stt_ms` is normally well under a second — it is almost never the complaint.
- `chat_ms` is the model call and varies widely.
- `spoke_ms` covers synthesis **and** playback, so it does not separate them.

### First-word wait (the silence before the bot talks)

Pair each `round complete` with the songbird speaking-state events:

```text
speak_start     = round_end - spoke_ms
first_word_wait = next(SpeakingState(MICROPHONE) at or after speak_start) - speak_start
```

This is the number the owner actually experiences as "slow to answer" and it is invisible in any single metric.

### Inter-piece gaps (the holes mid-reply)

Collect consecutive `SpeakingState(0x0)` → `SpeakingState(MICROPHONE)` pairs inside one round. Multi-second gaps mean synthesis and playback are **serialised**: nothing is generated until the previous piece finishes draining. A single reply has been measured with 11–15 s holes that way.

Report the three contributors separately and say which dominates before changing anything.

### Parsing pitfall

Strip ANSI escapes before parsing `journalctl -o cat` output (`re.compile(r"\x1b\[[0-9;]*m")`), or the timestamp regex matches nothing, the round count reads **zero**, and that looks like "no activity" rather than a parse failure. Assert the round count is non-zero before computing any statistic.

Full measurement and provider-verification procedure: `production-change-verification` → `references/voice-provider-integrations.md`.
