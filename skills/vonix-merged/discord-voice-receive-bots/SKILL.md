---
name: discord-voice-receive-bots
description: Use when a bot must listen to Discord voice for STT.
license: MIT
author: Venix Agent
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:discord-voice-receive-bots sha256:4b2f9e9fd9f4da3a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
## When to Use
- A bot needs to HEAR users in a Discord voice channel (transcription, wake word, voice logging).
- discord.py is installed but voice receive is missing — that's expected; discord.py has no receive support.
- Choosing a voice-receive stack at all: read "DAVE is mandatory" below BEFORE picking libraries.
- Switching a cascade (STT → text LLM → TTS) to a native speech-to-speech backend: see `references/gemini-live-realtime.md` for the verified Gemini Live wire contract and what such a migration does and does not fix.

## DAVE is mandatory — establish this before choosing any library

Since **2026-03-01** Discord requires the **DAVE** (Audio & Video End-to-End Encryption)
protocol on every non-stage voice connection. The voice gateway rejects a client that does not
support it with close code **4017** (`E2EE/DAVE protocol required`). Stage channels are the
only exception.

Consequences that decide the whole design:

- **Sending is fine, receiving is not.** A bot that does not speak DAVE can still *play* audio
  (it encrypts on the way out) while hearing nothing. "It joined and spoke fine" proves
  nothing about receive.
- **You cannot opt out.** Advertising `max_dave_protocol_version = 0` gets the connection
  refused with 4017, and clients that permit it (discord.py) retry forever — the bot
  join/leave loops.
- **Undecrypted audio looks exactly like a codec bug.** Packets arrive, every one is garbage,
  and the decoder raises `OpusError: corrupted stream`. Treat that error as **ambiguous**: it
  is either a genuinely corrupt packet or DAVE ciphertext reaching the Opus decoder. Confirm
  which before touching any decoder code (see the reinterpreted pitfall below).

**Establish DAVE support status before writing receive code.** For a Python bot that means
confirming the receive library actually implements DAVE decryption; the long-standing
`discord-ext-voice-recv` receive path does not, and has had no release since 2025-06. For a
new build, prefer a runtime whose voice stack already ships DAVE rather than monkey-patching
decryption into an extension that never had it. Stack-by-stack decision table, verified API
surface and the exact file/line references: `references/dave-receive-stacks.md`.

## Multi-speaker support rounds

For the owner's requested Nyx-style voice support workflow, capture each speaker independently until their question is complete, including while earlier answers are playing. Queue complete questions for the next five-second support round; do not split an in-progress question at the timer boundary. Preserve speaker identity and arrival order, then deliver replies one at a time, addressing each speaker by name. This is a requested behavior, not a claim that it is already implemented or verified.

Group channels add failure modes a single-speaker test never shows. Check all of these
before calling group support done:

- **Per-speaker deadlines must be independent.** One speaker going quiet must not
  extend or shorten another's utterance. Keep the deadline on the per-speaker VAD
  record, not on a shared round object.
- **Reclaim tracking slots when an utterance closes.** A per-speaker VAD entry that is
  removed only on disconnect means every person who has ever spoken permanently
  consumes a slot, so in a long-lived channel the tracked-speaker cap fills and
  newcomers are silently refused. Release the buffer AND the ssrc→user binding when
  the speaker goes idle; the next speaking-state update re-establishes it.
- **Make speaker-cap truncation visible.** A round that keeps N speakers and discards
  the rest must report the count to a stat and a log line. Otherwise a person's whole
  question disappears with no trace, and no test will notice.
- **Decide which end of the queue survives the cap, deliberately.** Keeping the FIRST
  arrivals answers whoever has waited longest and throws away the newest questions,
  which is backwards for a low-latency support channel; keeping the newest is usually
  right, but either way it is a documented choice with a test, not an accident.
- **Merging speakers into one model turn is fine when the prompt does it explicitly.**
  One call per round is cheaper and more coherent than N calls, provided the prompt
  states that several people spoke, names each speaker, and asks for one labelled
  answer per person — and the reply is split per speaker before playback.

Before activation, specify participant notice and applicable consent, audio/transcript retention, authorized processing routes, admin-only join/stop permissions, bounded queues and overload behavior. Test overlapping speech, capture during playback, order, speaker attribution, interruption and restart handling, and the real Discord voice round trip; do not claim 24/7 reliability from service-active alone.

## Setup
1. Confirm DAVE support first (see the section above). If the receive library predates DAVE,
   no amount of setup work makes it hear anything.
2. `pip install discord-ext-voice-recv` (pulls PyNaCl).
3. Load system opus FIRST or every packet fails:
   `discord.opus.load_opus("libopus.so.0")` — discord.py does NOT auto-load it on Linux (it only ships Windows DLLs).

## Receive API (real signatures, not the docs)
- Connect with receive support: `await channel.connect(cls=voice_recv.VoiceRecvClient, self_deaf=False)`.
  `self_deaf=True` mutes receive — keep it False.
- Subclass `voice_recv.AudioSink`, implement `write(self, user, data)` where `data: VoiceData`.
  `data.pcm` = decoded 48kHz stereo s16le PCM (20ms/opus frame = 3840 bytes). `user` may be None (silence fill).
  Set `wants_opus()` → False to get PCM not raw opus.
- `vc.listen(sink, after=cb)` / `vc.stop_listening()` / `vc.is_listening()` (NOT start_recording — that's an older fork's API).
- Playback unchanged: `vc.play(discord.PCMVolumeTransformer(discord.FFmpegPCMAudio(path)))` works on VoiceRecvClient.

## Feeding received audio to STT

- **Pass a float32 numpy array to Whisper, never a file path.** faster-whisper's
  file-path branch calls `av.open(..., metadata_errors=...)`, which older PyAV
  builds reject (`TypeError: unexpected keyword argument 'metadata_errors'`),
  killing the transcription every time. An in-memory array skips that code path
  entirely and removes a temp-file round trip. Verified: identical audio
  transcribes correctly as an array and raises as a path.
- Convert once, explicitly: 48k stereo s16le -> mono -> 16k -> `float32 / 32768`.
  Keep the conversion in ONE helper and unit-check it against a known clip
  before trusting the pipeline (expected length = source_seconds * 16000).

### When Whisper returns an empty string on real speech

Work the elimination in this order; do not guess at model settings first.

1. **Use a known synthetic clip or an explicitly authorized, short-lived diagnostic capture.** Inspect duration, peak and RMS in memory first. Persist real voice only when the approved data-handling and retention rules permit it; restrict access and remove it under the approved cleanup procedure. Permanent recording of every utterance is not a diagnostic prerequisite.
2. **Measure before guessing.** Inspect duration, peak, RMS and zero-crossing
   rate in memory; use a saved array only when capture and retention were authorized.
   Plausible signal levels alone do not prove intelligible speech or exonerate
   preprocessing; compare with a known-good synthetic clip through the same path.
3. **Confirm the spectrum looks like speech** — energy concentrated in
   1-3.4 kHz with a fundamental around 100-300 Hz. This distinguishes
   "valid audio Whisper refused" from "noise or silence all along".
4. **Test STT independently with a known-reference clip through the same helper.**
   Assert the expected words, especially domain-critical nouns, and record the
   actual process exit status. Non-empty transcription and low latency are not
   accuracy proof: synthetic speech can be misheard, so distinguish a failed
   synthetic gate from evidence about real human speech. Run real-voice tests
   only with authorized capture and data handling.
5. **Only then touch decoder settings** — `beam_size`, `condition_on_previous_text`,
   `vad_filter`, `no_speech_threshold`.

Diagnostic worth knowing: forcing `no_speech_threshold=1.0` makes Whisper emit
its classic hallucination ("Thanks for watching!") on audio it cannot parse.
That output means **Whisper hears nothing intelligible** — it is NOT a
successful transcription, and treating it as one sends you down the wrong path.

## Richer debugging signal from the VAD loop

Log at both edges of the utterance, not just at transcription:

```
[vad] speech started (rms=0.1577)
[vad] utterance complete: 3.5s
[dbg] captured 3.33s peak=1.0000 rms=0.1596
[stt] transcription completed (non-content metadata only)
```

These markers help locate the failing stage without logging voice content.
Do not log speaker names, transcripts, or audio paths unless the approved data
handling and retention policy permits them. A missing `speech started` marker
suggests an input or threshold problem; an empty transcript needs checks across
capture, preprocessing, and STT.

## Restricting the bot to specific speakers

Filter inside `AudioSink.write`, before anything is buffered — not after
capture. Drop `data.pcm` when the user id is not allowlisted, so other members'
audio never reaches the VAD, the disk, or the model:

```python
if self.allowed is not None and uid not in self.allowed:
    return
```

Take the id from the sink's `user` object; `user` can be None on silence-fill
frames, so guard for it. Keep the allowlist in config (`allowed_user_ids`), not
in code — the owner will want to change it without editing the bot.

## Pitfalls
- **`OpusError: corrupted stream` is two failures wearing one message.** Either a genuinely
  undecodable packet, or DAVE ciphertext that was never decrypted. Check the voice connection's
  `dave_protocol_version` first: if DAVE is active, decryption is the problem and no decoder
  patch will help. Only if DAVE is inactive is it a real codec issue.
- PacketRouter thread DIES on the first undecodable opus packet and silently stops all receive,
  so a single error makes the bot permanently deaf for that session. If you have confirmed the
  packets are genuinely corrupt (DAVE inactive), monkey-patch `voice_recv.opus.Decoder` with a
  subclass whose `decode()` catches `discord.opus.OpusError` and returns
  `b"\x00" * (SAMPLES_PER_FRAME * 2)`. Decoder() is instantiated inside opus.py, so patching the
  module attribute works. A DAVE session that drops keys will still produce burst decryption
  failures — those belong in the DAVE layer, not here.
- "Received unexpected rtcp packet: type=200" spam every second = sender reports; harmless.
- "packets were lost being flushed in decoder-<ssrc>" warnings appear while a user speaks; harmless.
- VAD on the received PCM: frame RMS with ~0.012 start / ~0.006 stop and ~1.2s
  of silence to close an utterance. Discord voice arrives post-AGC and clean, so
  measured speech RMS runs ~0.05-0.16 with silence near 0.000-0.006 — there is
  plenty of separation and the exact thresholds are not delicate. Poll the sink
  on a ~100ms timer and close the utterance from the timer loop, not from inside
  the audio callback.
- **Drive the endpoint from WALL TIME, never from a count of received frames.** This
  is the highest-value rule in this skill. A silence counter that advances inside the
  frame handler freezes the moment packets stop arriving — Discord's own noise
  suppression, a lost RTP packet, a client hiccup, or simply the gap after a syllable
  — so the close condition never evaluates and the utterance stays buffered until
  that speaker's NEXT frame, which may be their next question or never. The symptom
  is reported as "it sometimes doesn't hear me" while the audio was captured
  perfectly. Arm a per-utterance deadline (`close_at = last_frame + close_ms`) on
  every speaking frame including the first, refresh it on each frame, and run a sweep
  on the existing ~100ms timer that closes anything past due. Frame counting cannot
  substitute: there are no frames to count. On songbird/Rust, `VoiceTick` carries
  `silent: HashSet<u32>` alongside `speaking` and reading only `speaking` reproduces
  this exact bug; on the Python sink there is no callback at all when packets stop,
  so the timer sweep is the only possible closer.
- **Arm the deadline on the opening frame too.** The branch that first trips the RMS
  start gate normally returns immediately, so arming only on later frames leaves a
  one-frame utterance permanently open — the same stranded-utterance bug in miniature.
- **Close on wall time, and say so in the code.** A speaker who stalls mid-sentence is
  closed after the deadline even if they resume, and their remainder becomes a second
  utterance. That is strictly better than waiting forever, but it is a real trade and
  belongs in a comment rather than in a surprise.
- **Measure RMS on whole 20ms frames aligned to the buffer start.** A partial
  leading buffer plus a fixed `[-3840:]` tail slice straddles frame boundaries
  and yields a meaningless number. Slice `[i*FRAME_BYTES:(i+1)*FRAME_BYTES]`,
  or verify `len(buf) % FRAME_BYTES == 0` before trusting a tail-window RMS.
  Voice-data buffers are NOT guaranteed to start on a frame boundary.
- Disconnect handling: Discord fires on_voice_state_update for BOTH joins and manual disconnects. If you auto-rejoin there, the bot fights the owner trying to kick it. Only rejoin on gateway resume (on_voice_state_update after reconnect), or not at all.
- Wake-word round trip measured ~2-4s: capture-until-silence dominates, not STT/LLM/TTS.
