# Hermes Voice and Speech

Voice work spans three distinct experiences. Pick the surface before tuning providers — the surface decides what is possible, and the provider decides the latency.

Source of truth: `https://hermes-agent.nousresearch.com/docs/user-guide/features/voice-mode` and the companion guide `/docs/guides/use-voice-mode-with-hermes`. Fetch them before making capability claims; this file is a map, not a substitute.

## The three modes (do not conflate)

| Mode | Platform | What it is |
| --- | --- | --- |
| Interactive microphone loop | CLI, TUI, desktop | `Ctrl+B` to record, VAD silence-detect auto-stops, transcribes, replies aloud, loop auto-restarts |
| Auto voice reply | Telegram, Discord, others | Spoken audio sent **alongside** text responses as message attachments |
| Voice channel | Discord VC | Bot joins the channel, listens to live speech, speaks replies back |

Wake word is separate: saying a configured phrase (e.g. "hey hermes") opens a fresh voice session on CLI, TUI, or desktop. `voice.stop_phrases` (default `["stop"]`) ends a voice chat hands-free and is strict — the whole utterance must match.

## Answering "can Hermes do X with voice?"

Never answer from memory or from a skills index. The native capability set is broader than it looks and changes between releases. Fetch the voice-mode page first. In particular, **Discord voice-channel conversation and wake word are built in** — they are not things to custom-build, and claiming otherwise sends the user into a needless project. Corollary: a chat platform with only file-attachment audio (Discord text channels, Telegram replies) is inherently slower than a local mic loop; that is a platform property, not a misconfiguration to debug.

## The latency trap (most common complaint)

Two independent causes. Diagnose which one, because the fixes are different.

1. **Async file-based STT.** Some provider lanes upload a whole recording and wait for a transcript. Symptoms: multi-second delay before anything happens, no partial text while speaking. Fix: enable streaming STT.

   ```yaml
   stt:
     provider: openai   # or xai, elevenlabs, or a streaming-capable plugin
     streaming: true
   ```

   Live STT needs its own credential: `OPENAI_API_KEY` for `openai` (the Nous-managed audio gateway serves *file* transcription only), `XAI_API_KEY` for `xai` (Grok OAuth login does not cover live STT), `ELEVENLABS_API_KEY` for `elevenlabs`. A plugin opts in by declaring `TranscriptionProvider.streaming_capable`. Local Faster-Whisper needs no key at all and is the right default on a machine the user owns.

2. **Non-streaming TTS model.** Streaming TTS starts speaking before the sentence completes; sync models render the whole utterance first. Model choice in the speech provider's catalog determines this.

When a user says voice feels slow, check provider lane and streaming flags before touching anything else.

## Native Discord voice setup

1. Confirm the active Hermes profile and choose between Discord audio attachments and live VC; read the current official voice-mode guide and `hermes --help` before changing settings. Check the target profile's `config.yaml`, **its own** `.env` key-presence metadata and Discord user allowlist; a sibling profile's secret is not automatically usable.
2. Resolve the requested TTS provider **and** named voice before persisting the voice ID. If the user corrects a provider or voice mid-setup, supersede the earlier choice; don't infer a provider from the voice name. For ElevenLabs, query the target account's voices catalog with a server-side `xi-api-key`, return only names and IDs, and confirm the selected voice belongs to that account. Catalog success is not synthesis or playback.
3. For Groq STT, select `stt.provider: groq` and `stt.groq.model: whisper-large-v3-turbo` when requested as V3 Turbo; keep `stt.streaming` off because Groq uses file transcription, not the live partial-transcription providers. Select `tts.provider: elevenlabs` and the verified `tts.elevenlabs.voice_id` for ElevenLabs. Use `hermes config set` and read back the YAML; a warning about an unseeded `stt.provider` config key is not proof that the runtime ignores an explicit provider—check the live transcription dispatch source. Preserve unrelated model and gateway settings.
4. Prepare dependencies through Hermes PM in the source checkout (`python -c "import pm; pm.sync_venv(['messaging', 'tts-premium'], explicit=True)"` for Discord plus ElevenLabs), not by modifying system Python. **Inspect `pm.environments.selected_venv(repo_root())` and probe imports in that selected interpreter**; PM can commit a new generation while the caller remains in its old interpreter, so a same-process `importlib` check gives a false installation failure. Check ffmpeg, Opus and Connect/Speak permission separately.
5. Treat credentials and config as staged until the gateway is safely refreshed. A gateway-hosted Discord session must not restart its own shared gateway; even with owner approval, activation requires an outside-shell operator and fresh process plus user-path read-back. Separately validate STT provider access, bounded transcription, billable TTS synthesis, decode/playback and the Discord VC round trip. A provider catalog probe blocked by an edge/WAF is **not** proof the key is invalid; preserve the gate as unverified and don't claim STT works.

- Python extras: `voice` (mic + playback, plus local STT where supported), `messaging` (`discord.py[voice]` pulls PyNaCl and opus bindings — required for Discord VC), `tts-premium` (ElevenLabs).
- System packages: PortAudio (mic/playback), ffmpeg (format conversion, all platforms), libopus0/opus (Discord voice codec), espeak-ng (phonemizer, local NeuTTS only).
- Discord VC additionally needs Connect + Speak permission for the bot in that channel.

## AllModels / `hermes-speech` voice selection

When the `hermes-speech` plugin is enabled it owns unqualified speech setup and management. Use its tools (`allmodels_speech_setup`, `allmodels_speech_manage`) and load the plugin's own skills — do not substitute generic `text_to_speech` or hand-edit speech config.

Rules learned the hard way when browsing the voice catalog:

- **Voices are scoped to the selected model.** A cross-model search returns hits, but each is usable only on a model named in its `compatible_models`. Changing the TTS model **clears the active voice**, so re-select a compatible voice in the same change and warn the user first.
- **Search by qualities, not by person.** Named-actor and celebrity voices are largely absent from every provider catalog for legal reasons. A request for a specific famous person usually returns nothing — redirect to descriptive terms (accent, age, gender, tone, pacing, use-case). If a catalog does contain a celebrity impersonation, treat it as an unofficial community upload that can vanish without notice; never present it as officially licensed.
- **Provider age/gender labels are tags, not measurements.** "Young"/"Adult"/"Mature" reflect whoever tagged the entry. Say so when a user picks by age, and offer a preview instead of asserting a match.
- **A language-tagged voice is native to that language.** A `de` voice reads German naturally; pointed at English text it usually carries a clear accent. "Accent in another language" and "native same-language voice" are different searches — confirm which one the user wants.
- **Previews do not mutate configuration.** `preview_voice` renders a sample on any compatible model/voice; `test_tts` tests only the saved model+voice. Both return a `media_directive` that must be included verbatim for the audio to be delivered. Use previews to compare candidates before committing, and include each result's directive exactly.

## Verification

Do not call voice working from a rendered audio file alone. Confirm which surface received it (a Discord text channel gets an attachment, not a live voice session), and for VC mode confirm the bot actually joined and the channel permissions allow speaking.
