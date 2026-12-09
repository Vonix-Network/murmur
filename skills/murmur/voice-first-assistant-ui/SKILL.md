---
name: voice-first-assistant-ui
description: Use for voice interfaces and picking TTS/STT engines.
license: MIT
author: Hermes Agent
version: 1.2.0
category: (root)
---

<!-- provenance: hermes-oro:voice-first-assistant-ui sha256:3c1563c6baade7f8; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Voice-first assistant interfaces

Use for microphone loops, wake words, push-to-talk, dictation, spoken replies, speech-provider setup and voice/canvas front ends. Own the speech and client lifecycle; do not replace an existing agent runtime merely to add voice.

## Setup workflow: configure before custom-building

1. Identify the surface and target profile: browser UI, native Hermes voice, Discord audio attachment and Discord voice channel are different paths. Load current native voice documentation before deciding an adapter is missing.
2. Inspect existing provider support, selected-profile key-presence metadata and speech settings before editing code. When the owner asks to **set up** a provider, validate its account path before building a custom wrapper. A catalog client is not an installed speech adapter.
3. Respect **direct / no orchestration** requests: use direct implementation tools instead of manager or implementation-worker fan-out. Retain applicable safety checks and keep unrelated framework work out of the setup.
4. Resolve credentials only in the target service's approved server-side store. Report key name, presence and source profile, never values; do not copy a sibling profile's key to make validation pass. When the owner points to a sibling product's speech engine, reuse its verified protocol/model lessons, not its credentials, runtime, or proof of activation in the target.
5. Validate read-only capabilities separately. Inspect a sanitized provider category before blaming a key; one HTTP 401/403 does not establish revocation, entitlement, or a permanent provider failure. If a bounded recheck succeeds, preserve the current key and leave the earlier cause unconfirmed unless evidence identifies it. A blocked catalog check cannot prove that synthesis is available or unavailable for the target account.
6. Choose a sensible voice/model default from the target account's current catalog and state the choice. Ask only when the answer changes the target, desired voice, access scope or authorized effect. Keep billable synthesis separate from catalog validation.
7. Exercise the smallest working slice, then add only missing adapter/UI behavior. Report **live**, **staged**, **unfinished** and **blocked** separately; unwritten code is not merely waiting for a key. If a needed decision was not delivered, ask it plainly in chat rather than silently building around it.

Completion milestones are distinct: key saved → catalog access → synthesis → playback → intended authenticated voice/session round trip. Name the proven hops and remaining owner actions. Use `references/server-speech-relay.md` for provider setup and ElevenLabs diagnostics.

## Runtime and spoken behavior

- Attach existing sessions to their supported native owner; retain the original profile, model, tools, policy, queue and transcript ownership. Do not copy history or introduce another writer as a voice shortcut.
- For a new custom conversation, a fast conversational lane may hand slow work to the owner-approved execution route. Check image/tool/context capabilities first; use real agent sessions when delegation is appropriate, not a bare chat completion pretending to execute work.
- When the owner wants a voice-conversation feel while continuing in Discord text, keep Discord as the text channel and answer in short, flowing, speakable sentences with correct grammar, contractions where natural, and little markup. Recover the intended request from interrupted or self-corrected dictation; omit discarded starts and expletives instead of echoing transcription noise or making the owner repeat an obvious request. Clarify only when the ambiguity changes the deliverable, such as words versus paragraphs. Do not infer authorization to join a voice channel, send an extra audio attachment, change TTS settings, or alter the agent's role. If the owner confirms they can hear the replies, accept that as owner-observed playback; a missing key in the current shell or optional package does not disprove a gateway delivery route. Distinguish owner-observed playback from a tool-verified provider route. When the owner selects a voice by name, switch only the selected profile's TTS voice ID using the live catalog and supported config CLI, preserve a mode-0600 preimage, read back the exact ID and validate config; never restart a hosting gateway or claim the active session reloaded without a separate effect and runtime proof. A catalog GET is read-only; do not spend synthesis credits merely to list choices. State what remains unverified and use honorifics sparingly rather than as a verbal tic.
- Persist app-owned conversations per turn and restore them on load. Write atomically and serialize per session. Distinguish ENOENT from parse/IO failure; preserve unreadable data and never overwrite a populated store with an empty in-memory session.
- Continue workers through their native stable session identity, not replayed chat history. Do not change execution identity when changing the voice interface.
- **A spoken conversation needs a different reply prompt, not a different renderer.** An agent whose persona says "prefer a list of facts over a paragraph" writes for a screen, and a text-to-speech engine then reads that screen prose aloud: paths spelled out character by character, hashes, `--flags`, backticks announced as punctuation. The fix is a request-level reply mode that changes the *system prompt*, because the shape is decided at generation time — no amount of client-side stripping recovers a sentence that was written to be read. Add the mode as a closed enum on the request (`mode: "voice" | "text"`, absent = text so existing clients are unaffected) and thread it to the prompt assembler. The voice prompt must **append** to the operating prompt, never replace it: a mode that swapped the whole prompt would let voice turns escape the honesty, scope and secrecy rules, so an operator could get an answer by speaking that the text surface refuses. Pin that with a test asserting every operating rule is still present in the composed voice prompt and that the voice prompt starts with the text prompt. Full prompt content, the silence contract, and the mutation proof: `references/spoken-reply-shaping.md`.

## Wake word and follow-up

- Detect and strip the wake phrase inside the running recognizer; do not stop/reacquire the mic on detection, because words after the phrase fall into the restart gap. Finalize on a pause, not the wake event (about 1.3 seconds for that lane).
- Match greetings loosely and accept a bare name; for Jarvis use `(?:hey|hi|ok|okay|yo)?[\s,]*jarvis\b`.
- Restart browser recognition from `onend` while listening, and recycle a recognizer that never ends with a bounded watchdog (about 10–20 seconds).
- Wake, dictation and push-to-talk must not overlap microphone ownership. Re-arm wake after the reply.
- Offer follow-up as a persistent on/off mode, without a duration in its name unless that duration is actually enforced. Reopen only after speech ends; never listen to the assistant's own TTS.
- Keep wake controls visible with an explicit permission/state badge. Do not advertise a wake word then leave it silently unarmed.

## Microphone lifecycle

- Keep one owner from permission request through asynchronous recorder finalization. Reuse a stream only for deliberately active continuous mode; otherwise stop its tracks on release/cancel.
- Suppress duplicate pending `getUserMedia` calls. Cancel/release must invalidate pending permission, and late-granted streams must be stopped immediately. Test delayed permission, repeated start and early release.
- Do not admit another capture until the old recorder's final `onstop` chunk is processed. Clean up tracks and restore state if construction, `start()` or `stop()` fails; test asynchronous finalization, not only synchronous doubles.
- Keep cancel distinct from commit in browser and hosted STT: Escape discards without an upload or agent submission; a second press can commit. Add explicit release when the engine disappears and a bounded capture watchdog (about 20–25 seconds) so listening never latches.
- For browser dictation use `continuous=true`, restart on `onend` while listening, and reset an independent quiet timer on every final/interim result. Commit after actual quiet (about 2.5 seconds), not the recognizer's first pause.
- For hosted STT measure microphone quiet after detecting speech. Elapsed recording time is not silence. If analysis is unavailable, expose manual commit and a hard limit instead of claiming silence detection.
- Manual commit must preserve finalized prefix plus interim suffix without duplication. A minimum-duration/tap guard must use captured utterance duration carried into the asynchronous handler, not transcription round-trip time.
- Check `isSecureContext` and `navigator.mediaDevices`; `SpeechRecognition` existing does not prove capture is allowed. Plain LAN HTTP cannot be fixed by moving transcription server-side.
- For private-IP HTTPS, use an actual IP-SAN certificate and explicit client trust; export public certificates only. A clicked certificate warning, an HTTPS URL or a TLS-bypass probe is not trusted-client proof. If native TLS uses a cert/key pair, half a pair must fail rather than downgrade to HTTP.
- Verify secure context, media API availability and acquired/stopped tracks in the actual browser. Label synthetic devices as synthetic. Use a safe HTTP contrast when available, but do not reopen plaintext exposure just to create one. See `references/server-speech-relay.md`.
- Show failures in the conversation, not only tooltips: permission denial → allow mic; capture error → device/ownership; network → engine failure. Display real `off/listening/capturing/follow-up/blocked/error` state and a live heard-transcript line.
- Push-to-talk shortcuts must work when the empty composer has focus; do not treat an empty input as active typing. Ignore key repeats and leave real editable content alone.

## Speech engines and playback

- Make engine, endpoint, model, voice and rate editable and persistent. Resolve saved settings per request; a restart-only shell variable or frozen startup copy is not a working selector. Keep configuration fields separate from secret-entry fields.
- **An advertised provider name is not necessarily the name the save endpoint accepts.** A registry that *lists* `elevenlabs` while the settings enum *deserialises* `eleven_labs` refuses every correct selection with `unknown variant`, so a working choice silently fails to save. Keep two explicit mappings — a readable catalog key for local lookups, a wire name for the POST — and populate the dropdown from the advertised list. Also select by **comparing canonical ids**, never by assigning the raw stored string: a `<select>` silently drops a value it has no option for, which blanks the control and makes every dependent model/voice list look empty. That reads as "this build has no engines" when the engine is present and only the read path is wrong.
- **An env-resolved status route and a persisted settings store are two sources of truth and will disagree.** A `/voice/status` that reports the engine from environment while the provider store still defaults to `off` shows the operator one value and leaves requests using another. Read both, state which wins, and make a save through the UI authoritative — or collapse them into one store. Report the disagreement rather than picking the flattering side.
- **A blocked `play()` is not a synthesis failure.** Browsers refuse audio until the page has had a user gesture (`NotAllowedError`). Treating that as a server failure triggers the fallback chain, and when the browser has zero installed voices — common on headless and minimal Linux desktops — the operator is told "browser speech could not finish this reply" for audio that was generated perfectly. Detect `NotAllowedError` specifically, keep the already-fetched clip, announce once that one click is needed, and play it on the next `pointerdown`/`keydown`/`touchstart` via a capture-phase listener that removes itself. Re-throw any other play error; do not swallow it. Arm the gesture exactly once per utterance — announcing before checking for an existing pending clip produces duplicate 'click once' bubbles that read as a stuck loop.
- **Never fall back to an engine that cannot run.** Before choosing browser `speechSynthesis`, assert it exists *and* that `getVoices().length > 0`; install-triggered voice loading is asynchronous and often empty. With no voices, report that the server engine failed *and* this browser has none, rather than calling into an engine guaranteed to fail and blaming the wrong subsystem. The same guard belongs on the up-front path, not only in the failure handler.
- Read the exact response **shape** before rendering a picker from it. Settings commonly nest one level deeper than the direction key (`stt.settings.provider`, not `stt.provider`). A field read one level too high is `undefined` for every value, and the resulting empty form is indistinguishable from a genuinely unconfigured engine.
- Preserve supported legacy identifiers across picker, validator and resolver. Test save → status → actual request. Show misconfiguration honestly instead of silently downgrading.
- Read current per-model voice and container capabilities before choosing defaults. Populate a real voice dropdown, retain a marked current custom selection, and prove its value reaches synthesis and produces decodable audio. Do not invent account metadata.
- A Test action must play the returned bytes through the same voice module. Do not generate a paid preview automatically on a dropdown change. Keep server speech and browser fallback distinct and visible.
- Browser `speechSynthesis` with a local-service voice is a local TTS option. Small rate variation can help natural delivery; retain cancel/barge-in and resume listening after speech. When a server TTS adapter wraps `speechSynthesis.speak` to fetch remote audio asynchronously, disable any `speechSynthesis.speaking` watchdog/autoplay-retry timer for non-browser providers so an in-flight HTTP synthesis request is never mistaken for a blocked browser utterance and billed twice.
- Default ElevenLabs speech to `eleven_v4_turbo` (both in UI selectors and native profile `tts.elevenlabs.model_id`) unless the owner specifies another model; omitting `model_id` in native TTS falls back to `eleven_multilingual_v2` at full credit cost. When auditing unexpected ElevenLabs credit usage, check `GET /v1/user/subscription` and `GET /v1/history` to separate UI speech from native profile/Discord TTS, and account for per-model credit multipliers versus local raw text-character counters.
- **Choose a local TTS engine by measured RTF on the target host, not by published benchmarks or sample quality.** Vendor realtime figures are taken on undisclosed hardware and miss by multiples — a lane claiming 3× realtime at 8 cores measured 1.93 s of compute per second of audio on a 6-core laptop. Measure load time and steady-state separately, discard the first run, and disqualify anything above ~1.0 RTF before recommending it for a live loop. On CPU-only hardware, **natural delivery and emotional control are mutually exclusive**: emotion is an autoregressive-model property and that model is exactly what the CPU cannot feed. State that plainly rather than recommending the model whose samples sound best. Verify the host first — a model documented as needing CUDA and ~9 GB VRAM is not a local option on integrated graphics regardless of weight size. Engine measurements, per-engine wire quirks (raw PCM, watermarker dependencies, voice-file fetching) and the venv-before-benchmark rule: `references/local-tts-engines.md`.
- Give every utterance an end/error/timeout cleanup path bounded by text length. Release audio/object URLs on finish, failure or cancellation; a missing `onend` must not leave the app speaking forever.
- **Use exactly one module for all speech output.** A second private `speak()` in another file — an orb bridge, a chat widget, a replay handler — that calls `speechSynthesis.speak` directly fires *alongside* the configured engine, so every reply is spoken twice in two voices. The reported symptom is "it is running browser TTS and another at the same time"; the cause is always two owners, never a fallback misfiring. Make the non-owning module delegate (`if (window.<Engine>.speak) { <Engine>.speak(text); return; }`) and keep its own `speechSynthesis` call only for the branch where no engine exists. Prove it by **counting, not listening**: wrap both `speechSynthesis.speak` and the engine's `speak`, drive one reply, and require `engine=1, browser=0`. A page sounds fine whether it speaks once or twice — only the count distinguishes them.
- Probe recognition, synthesis and audio-context capabilities. Disable unsupported controls with the actual reason; do not leave an apparently armed no-op.
- Drive visualization from owned audio/analyser data, or real utterance boundary timing if audio cannot be tapped. Never simulate production amplitude with an oscillator; return control with `setVolume(null)` when done.
- Show STT privacy/latency tradeoffs. Prefer a local lane only when requested, keep alternatives reachable, and require a configured/ready server before presenting a hosted engine as working.

## Voice UI and reference components

- Keep conversation, typing, captions and controls usable beside a separate orb stage; do not overlay controls on the animation or remove chat on mobile.
- Measure stage, composer, captions and controls at desktop/tablet/mobile/short sizes, including open composer. Assert both horizontal and vertical bounds and real pointer hit targets; document overflow alone can hide clipped children.
- Treat supplied orb/HUD components as renderers, not production behavior. Remove simulated speech/state and demo shortcuts on every served route. Bind real input at the existing input seam, including capture-phase handlers that consume shortcuts.
- **A rebuilt surface must re-provide every DOM id the engine binds, or the engine loads and silently does nothing.** Before handing a voice/orb surface to a worker, enumerate the ids the engine queries (grep the engine for `getElementById`, `querySelector('#…')`, and its bound control list) and put that list in the brief as a contract: removing, renaming or repurposing a bound id is a regression, and a control that cannot be ported must be reported rather than omitted. The failure mode is deceptive — the orb canvas still paints and the page looks alive, so only the missing sockets reveal that push-to-talk, follow-up, wake word, engine toggles and the design picker are dead. A brief that says only "reuse the voice mode" will be read as "render the canvas" and the surrounding controls will be rewritten away.
- When replacing a voice surface, keep the engine files byte-identical and record their hashes before handing them over; after the work, re-hash to prove the engine was not edited. Diffing byte-identical files separates an engine regression from a screen regression in one step.
- If `onSend` paints only for typed input, voice submission must paint its own bubble. Preserve transcript ancestry, remove demo greetings/title rewrites and avoid unconditional idle resets in `finally`. Exercise `thinking → speaking → idle`.
- Paint once on data/resize even when hidden; do not depend solely on `requestAnimationFrame`. Check `visibilityState` before diagnosing a blank canvas and use a low-rate hidden-state fallback. Honor reduced motion.
- Read `references/orb-integration.md` and `references/headless-ui-verification.md` for implementation depth.

## Background reports and truthful state

- Completion reporting needs a chime, unread counter and spoken summary; use a hidden-window OS toast only when enabled and permission is granted. Persist a seen-set and use a poll fallback (about 20 seconds) so dropped streams neither lose nor repeat reports.
- Answer worker-state questions from a listing fetched in that turn, not memory or a prompt snapshot. Carry PID-reconciled status, last activity, queue depth, workspace and report identity; return short speakable lines rather than a nested JSON blob.
- After supervisor restart, distinguish an interrupted/unknown run from a verified completion. Do not replay accepted work or assert an exit without evidence.
- Preserve a one-writer rule in shared source. Inspect and reconcile sibling changes instead of reverting them.

## Loopback boundary and verification

- Screen/typing APIs need Host/Origin validation and the intended authenticated route even on loopback. Use existing native auth where available; a standalone app can use an HttpOnly/SameSite cookie plus a supported script header. Keep credentials out of speech and UI reports.
- Fixture tests prove logic/wire handling, not live providers or human audio. Assert actual request method, multipart parts, format, byte count, selected model/voice and no secret echo; never present fixtures as deployed telemetry. For a voice-requested long-form deliverable, preserve the exact requested unit and count it mechanically before delivery. Prefer a downloadable document with a short spoken introduction over putting hundreds of paragraphs into a Discord reply that TTS would read aloud; label the spoiler boundary when the material includes story reveals.
- Verify the intended authenticated path, console/network errors, rendered text and geometry. A health 200 or parsed bundle does not prove composer submission, mic capture or playback.
- Separate synthesized-audio transcription, browser capture, authenticated relay, inference, playback and physical-device checks. Never claim to hear audio or inspect pixels without the required channel.
- Separate model warm-up from steady-state latency measurements. End with cleanup of owned fixtures, streams, browser profiles and temporary servers; report rollback or evidence deliberately retained.

## On-demand references

| Need | Load |
|---|---|
| Provider-first setup, ElevenLabs catalog/error handling, server relay, TLS and wire tests | `references/server-speech-relay.md` |
| Browser engine comparison and local Whisper | `references/browser-voice-engines.md` |
| Local CPU-only TTS: engine comparison by measured RTF, emotion-vs-speed tradeoff, per-engine quirks | `references/local-tts-engines.md` |
| Spoken reply shaping: voice-vs-text system prompts, append-not-replace rule, silence contract, prompt-assembly mutation test | `references/spoken-reply-shaping.md` |
| Headless speech doubles, browser/canvas and audio verification | `references/headless-ui-verification.md` |
| Real input/state binding for reference orb components | `references/orb-integration.md` |
| Synthetic-audio fixture generator | `scripts/synth-speech-wav.ps1` |
| Existing local OpenAI-compatible Whisper server | `scripts/whisper-server.py` |
