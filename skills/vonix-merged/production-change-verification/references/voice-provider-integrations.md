# Voice provider integrations

Use this reference for provider-backed voice, STT, TTS, or Discord voice-path candidates. Keep the control rules in `SKILL.md`; this file contains protocol depth and reusable checks.

## Provider protocol procedure

1. Record the current official contract: exact model and voice IDs, endpoint, output format, authentication header, request frames, completion signal, and structured errors.
2. Put model, voice, URL, and credential *name* in explicit configuration. Reject incompatible URL schemes at load time. Never put a credential in a URL, query string, source file, fixture, or log.
3. Keep provider I/O behind the existing abstraction. Bound request duration, utterance length, response bytes, decode work, and total wait time before audio reaches the playback path.
4. Test parsed JSON fields and frame order, not serialized substrings. Include a negative assertion for a field belonging to a different provider protocol.

## ElevenLabs Text-to-Dialogue WebSocket

For the ElevenLabs v4 Turbo lane:

- Model: `eleven_v4_turbo`.
- WebSocket: `wss://api.elevenlabs.io/v1/text-to-dialogue/stream-input` with `model_id=eleven_v4_turbo` and `output_format=pcm_24000` query parameters.
- Authentication: `xi-api-key` HTTP header only; never move it into the URL or diagnostics.
- Initial frame: a `voices` array containing the selected voice ID.
- Input frame: `inputs` containing the text and an explicit `new_turn` value.
- Flush: send the documented `close_socket` frame, then consume messages until the final signal or bounded timeout.
- Audio: base64-decode and validate signed 16-bit PCM framing before constructing internal speech; reject odd byte counts and oversized responses.
- Errors: inspect structured provider errors, redact values, and return a stable local error. Do not echo URLs or payloads that could contain keys.
- Do not copy ordinary TTS-WebSocket-only fields into Text-to-Dialogue. Keep `generation_config` absent unless current official documentation changes the contract.

A local fake WebSocket should strictly assert the selected voice, text, `new_turn`, absence of `generation_config`, close sequencing, final handling, and PCM output. It proves framing only—not account entitlement, network access, provider generation, or Discord playback.

## Staging, rollback, and evidence boundaries

- Keep the repository template disabled and use a separate protected runtime config for staged activation. Required credentials must be checked by name/presence without printing values; local secret files must remain mode `0600`.
- Keep Kokoro or another local provider as a separately testable rollback service. The active provider unit must not acquire an unnecessary dependency on the rollback unit.
- Treat WireGuard reachability, control-plane health, provider generation, VC join, and audible playback as distinct gates. Passing one does not prove the others.
- Report the candidate as local-only or blocked when credentials or owner effect authority are unavailable; never turn a build, process-active state, or fake peer into a live-path claim.

## A Cloudflare `error code: 1010` from a provider is usually YOUR probe, not the worker

Groq (and other Cloudflare-fronted provider APIs) block requests whose User-Agent looks scripted. Python's `urllib` sends `Python-urllib/3.x` by default and gets HTTP **403 with body `error code: 1010`** on `POST /openai/v1/audio/transcriptions` — for every clip size, model, and audio length, which reads exactly like an account or entitlement failure.

It is not. Measured on the Nyx VPS: the same key and the same real WAV returned `200` with an empty UA, `reqwest/0.12`, `curl/8.5.0`, and `nyx-voice/0.1.0`. The Rust worker uses `reqwest` with no default UA, so **the production path was never broken** — only the Python diagnostic.

Rules before filing any provider 403 as a candidate defect:

- **Reproduce with the production client, not a convenience one.** Build a throwaway crate pinned to the worker's exact `reqwest` version AND feature set (copy the workspace line, e.g. `default-features = false, features = ["json", "multipart", "rustls-tls-webpki-roots"]`; the default `openssl-sys` build fails without OpenSSL headers), then replay the worker's exact request shape (field names, filename, mime, `bearer_auth`).
- **Vary the UA before concluding anything.** absent vs `""` vs `curl/8` vs `reqwest/0.12` distinguishes a WAF signature block from an auth or payload problem in one run.
- **`error code: 1010` means WAF fingerprint, not HTTP semantics.** Report it as a probe artifact and keep the credential and the account out of the finding.
- **A Cloudflare 1010 body is not JSON.** A parser expecting `{"error": ...}` reports `UNPARSEABLE`, hiding the real cause; print the raw body prefix.
- **Check per-route behaviour.** `GET /openai/v1/models` returning `200` while `POST` returns `403` points at a WAF route rule, not the credential.

## Reviewing live voice behaviour ("how does it actually perform?")

When the owner asks how a voice feature behaves now, do not answer from source. A voice path has four separate latencies and only the journal knows them.

1. **Pull the round summaries and the speaking-state transitions into one timeline.** The worker logs a single line per round carrying `stt_ms`, `chat_ms`, `spoke_ms`, and the count of speakers/segments; songbird logs `Changing to SpeakingState(MICROPHONE)` / `SpeakingState(0x0)` at each start and stop. Those two streams together reconstruct the whole round.
2. **Compute the first-word wait as `speak_start - (round_end - spoke_ms)`, then find the next MICROPHONE event.** That gap is synthesis time the listener spends in silence — it is usually the dominant complaint and it is invisible in any single metric.
3. **Compute inter-piece gaps from consecutive stop→start pairs inside one round.** A gap of several seconds mid-reply means synthesis and playback are serialised: nothing is generated until the previous piece finishes draining. Report the actual numbers; "serial synthesis" alone does not convey a 14-second hole.
4. **Separate the three contributors and rank them.** Typically STT is sub-second and irrelevant, the model call varies widely, and TTS plus serialisation dominates. Naming the wrong one sends the repair at the wrong layer.

Strip ANSI escapes before parsing `journalctl -o cat` output — the timestamp regex silently matches nothing otherwise and the parser reports zero rounds, which reads as "no activity" rather than a parse failure. Assert the round count before computing statistics.

### Prove markup audibility by A/B synthesis, not by reading the parser

Whether a markup artefact is *audible* is a measurable fact, not a code-reading question. Synthesise the same sentence with and without the suspected marker through the real provider and compare audio duration:

- a `## 1 ` header prefix added ~0.7 s to an otherwise identical sentence;
- a bullet run cost ~1 s over the same words said plainly.

Any positive delta proves the marker is being vocalised. This converts "I think it reads the hashes" into evidence, and it is the only cheap way to size the waste.

### Look at the model's real reply shape, not the shape the prompt asks for

Read the actual reply text out of the turn log rather than trusting the prompt's requested format. A model that writes `## 1 Yeah, close enough…` — header and answer on one **line**, with a *number* instead of a name — breaks a parser written for `## <name>` on its own line followed by the answer. The failure mode is silent: the header swallows the whole line as a "name", the segment body is empty, it is dropped, the whole-reply fallback fires, and the listener hears the raw markup.

Two rules follow:

- **Validate a header label against the round's actual speakers** (name or user id) instead of guessing from punctuation or length. Punctuation heuristics cannot distinguish `## Alice` from `## Sure thing`, and they will eventually speak a paragraph as a name or drop a real one.
- **Never let a numeric label become a spoken name.** Speaker/user ids are numeric, so the numeric check must run *before* the speaker match, or `## 1` resolves to user `1` and the listener hears "one,".

## Co-located worker topology and activation preflight

Use this sequence when a voice worker is moved beside its gateway or other listeners:

1. Inspect live listeners with `ss -ltnp` (or an equivalent service-specific read), the affected `systemctl cat` units, and the live runtime config before choosing a bind port. Reserve a port only after confirming it is not already owned by an MCP/API/service listener; a source default is not live availability.
2. Reconcile the selected loopback bind and handoff URL across code defaults, config, CLI help, unit files, tests/fixtures, documentation, and the live config. Search for the old host, port, proxy role, and transport names, then classify intentional historical references instead of leaving active stale guidance.
3. Inventory required protected environment assignments by variable name, presence/count, owner, and mode only. If a direct STT/TTS credential is absent, stop before staging or activating the provider-selected config and report the exact variable plus protected file as the owner action; do not silently fall back to local audio or claim a live provider path.
4. Keep deployment effects separate from source acceptance. A passed build, a staged unit, an occupied process, a fake provider peer, or a successful control-plane health check does not prove provider generation, Discord voice-channel join, or audible playback; obtain fresh read-back for each gate.

## Native audio/codec libraries are a separate runtime gate from the binary

A Rust voice worker links `libopus` (via `opus2`/songbird) dynamically. A build host with `libopus-dev` links fine, and a VPS without `libopus0` fails at **exec** time with `error while loading shared libraries: libopus.so.0` — which presents as a service that cannot start after an otherwise successful deploy.

- Run `ldd <binary> | grep 'not found'` on the target host BEFORE installing, and treat a missing codec lib as an activation blocker to fix (install the runtime package, e.g. `libopus0`), not as a candidate defect.
- The gateway binary has no opus dependency; only the voice worker does. Do not install codec packages on the gateway's account.
- After installing, re-run `ldd` and `--version` to prove the loader is satisfied, then smoke-start the worker against the staged config with a short timeout and confirm its bind line before installing the unit.

## Voice block replacement: rewrite the whole block, verify the untouched remainder

A live `voice:` block often carries hand-edited production values (engine, notice channel, allowlists) that the repository template does not. Replacing individual keys drifts; replacing the block wholesale risks clobbering unrelated production settings.

Extract the live config, locate the `voice:` block's exact line range, regenerate only that range from the reviewed template, then assert **byte-for-byte** that the lines before and after are unchanged. Parse the result with the same library the service uses, and on the host source the unit's `EnvironmentFile`s and run the service's own `check --config` against the staged file before installing it.

A healthy service start plus an independent review does not cover a config file assembled by string surgery; the parse plus blocker gate is the proof.

## Reusable command gates

Run after the final edit and before pinning the candidate:

```text
cargo fmt --all -- --check
git diff --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
cargo build --release --workspace
systemd-analyze verify systemd/nyx-voice.service systemd/nyx-kokoro.service
systemd-analyze security --offline=yes --no-pager systemd/nyx-voice.service
```

Then compute the exact final diff digest and send that pin to an independent read-only verifier. If any material path changes after review, recompute the digest and rerun affected gates; never carry forward a verdict for the old candidate.
