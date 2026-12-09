# Server-side speech relay

When voice must work for **every user of one deployment** — one engine, one key, one
transcript quality — the browser should not be the engine. Hosting one whisper for
the deployment removes the per-browser cloud key and makes every user's experience
identical.

It does **not** fix a blocked microphone, and it is important not to claim it does.
Recording is still `getUserMedia`: on `http://192.168.x.x` the browser exposes no
`navigator.mediaDevices` at all (while `window.SpeechRecognition` still exists, so
naive probes report ready), which means there is no audio to upload to any
server-side engine. Only a secure context fixes that — see below.

## Secure context comes first

Run the relay and TLS together when the deployment is reached by address rather
than by `localhost`. The two solve different problems and neither replaces the
other:

| Problem | Fixed by |
|---|---|
| no `getUserMedia` on a LAN origin | TLS (or browsing from `localhost`) |
| per-browser keys, inconsistent transcripts | server-side engine |

- Configure TLS from a certificate/key **pair** of file paths, never inline key
  material: `…_TLS_CERT` (PEM chain, leaf first) and `…_TLS_KEY` (PKCS#8, RSA or
  SEC1). Setting one without the other is a **startup error**, not a fallback — an
  operator who configured a certificate expects TLS, and serving cleartext instead
  is a downgrade they never asked for.
- Check the application's live help/configuration for native TLS support before choosing termination. Reuse a supported native TLS listener or an established mature reverse proxy; do not invent server flags or patch the application merely to avoid a proxy.
- For a private IP, use an IP-SAN certificate and an explicit client-trust path. A dedicated private CA is one option; keep its state private and export only its public root. Do not silently install trust or present a browser certificate-bypass flag as another device's trust validation.
- For a Caddy-based candidate, non-starting `caddy adapt --config <Caddyfile> --adapter caddyfile` can inspect routing before provisioning. Do not assume `validate` or `run` is side-effect-free when an internal issuer can create CA material. Preserve the existing application's auth gate when moving its upstream to loopback.

- Log `scheme=https` and the certificate's subject at startup, so "is TLS actually
  on" is answered by the deploy log rather than by guessing.
- Prove both directions in **one** browser session: over https `isSecureContext`
  true, `navigator.mediaDevices` present and a real `getAudioTracks()` entry after
  permission; over http `navigator.mediaDevices` undefined and a `TypeError`. The
  contrast is the evidence; a single successful https probe can be a localhost
  artifact.

## Routes

Three routes on the existing HTTP server; the browser keeps its own engine as a
fallback rather than as the only path.

| Route | Body | Answers |
|---|---|---|
| `GET /api/voice/status` | — | `{engine, stt:{configured,ready,model}, tts:{...}, key_env, key_present}` |
| `POST /api/voice/transcribe?name=audio.webm` | raw audio bytes | `{text, engine}` |
| `POST /api/voice/speak` | `{text}` | audio bytes, `Cache-Control: no-store` |

`status` is what the UI branches on. Return `ready` per direction, not one overall
flag, so a deployment can transcribe without synthesising and the console can say
which half is missing.

## Engine contracts: identify the provider's actual wire format

The following shape applies to OpenAI-compatible engines. Do not send it to a provider's native endpoint merely because both return audio; ElevenLabs uses a different header, voice-id path and request schema.

- **Transcription**: multipart `POST` with parts `file` and `model`; answers
  `{"text": "..."}`. The `filename` matters — the endpoint sniffs the container, so
  derive the extension from the blob's MIME type (`webm`/`ogg`/`m4a`/`wav`) and
  refuse formats the engine will reject rather than uploading them.
- **Speech**: JSON `POST` of `{model, input, voice, response_format}`; answers audio
  bytes with an `audio/*` content type.

### ElevenLabs differs on three axes — build the request per engine

A single "OpenAI-compatible" request builder cannot drive ElevenLabs. Each of these
produced a hard failure while the configuration looked completely correct, which is
the worst shape of bug: right key, right URL, permanently refused.

| Axis | OpenAI-compatible | ElevenLabs |
|---|---|---|
| Auth header | `Authorization: Bearer <key>` | `xi-api-key: <key>` |
| Voice selection | `voice` field in the body | **path segment**: `/v1/text-to-speech/<voice_id>` |
| Body | `{model, input, voice, response_format}` | `{text, model_id, output_format}` |

Practical consequences:

- Branch on the engine **inside the speak function** and build `(url, body)` per
  engine. Normalising everything into one body shape and posting it at a base URL is
  what makes a bearer-only client 401 every call.
- A voice id is opaque and must be used literally — never trimmed, lower-cased or
  percent-encoded. Reject an unusable id instead of repairing it; a repaired id
  addresses a different voice than the operator picked.
- `GET /v1/models` lists `eleven_v4_turbo` and friends; the request must carry
  `model_id`. Default to `eleven_v4_turbo` unless the owner names another.
- Voice catalogs for ElevenLabs are per-account and addressed by id, not a small
  fixed set of names. Treat an unknown catalog as **unverified**, not as empty:
  pass the configured id through and let the provider answer, rather than rendering
  an empty dropdown that reads as "this engine has no voices".

### One key per direction, not one key for the deployment

A deployment that transcribes with Groq and speaks with ElevenLabs has two
credentials from two vendors. A single `key_env` forces either the wrong key onto
one direction or the right key to be sent with the wrong header.

- Keep `key_env` (synthesis) and `stt_key_env` (transcription) separate; fall back
  to the synthesis variable only when no transcription variable is set, so existing
  single-provider deployments keep working unchanged.
- Select the key by **direction** at request time and report it per direction in
  `status`. "Key present: yes" with no direction attached hides the exact case that
  breaks: a working STT key makes the TTS half look configured when it is not.
- Give the operator a preset that pairs the two (e.g. Groq whisper in, ElevenLabs
  out) so "set up voice" is a model name plus two keys, not a blank page of URLs.

## ElevenLabs account setup and catalog diagnostics

Use this sequence before custom adapter work. The read-only catalog path is verified; catalog success does not establish synthesis entitlement, audio quality, app playback or completed integration.

1. Confirm the target profile and secret store before resolving any key. Ask the owner to create/manage a key at `https://elevenlabs.io/app/api/api-keys` and save `ELEVENLABS_API_KEY` through an approved secret-entry path. In a Hermes dashboard, verify the profile selected on `/env?profile=<profile>` before entry; a login redirect is not proof the key was saved. Do not copy keys between profiles or ask for them in chat.
2. Keep the value opaque to the assistant. A local server-side client may load the selected profile's `.env` using `dotenv_values(profile_home / ".env", interpolate=False)` and use its `ELEVENLABS_API_KEY` in the `xi-api-key` header. Do not put it on shell argv, in browser speech code, reports, hashes or error text. A presence boolean means only **saved**, not **authenticated**.
3. Pin a catalog-only request scope before making provider calls. Verified request shapes are `GET https://api.elevenlabs.io/v1/models` and `GET https://api.elevenlabs.io/v2/voices?page_size=100`, with `Accept: application/json` and the server-side `xi-api-key` header. Use normal TLS verification, reject redirects, bound response bytes and do not generate speech during authentication checks.
4. Evaluate the two endpoints independently. Record each HTTP status and a sanitized provider category, not one aggregate 'bad key' verdict. For an error body, allow only known category tokens such as `missing_permissions` or `invalid_api_key`, plus recognized permission names such as `models_read` and `voices_read`. Never print the raw `detail.message`, body or exception string because it can echo request data.
5. If a 401 is ambiguous, perform a bounded read-only recheck against the same declared profile/store before proposing credential changes. Distinguish a scope refusal from explicit invalid/revoked-key evidence. If the recheck succeeds, keep the current key and say the earlier failure was not reproduced; do not invent a cause such as propagation or permissions without evidence.
6. Filter the model response using `can_do_text_to_speech`. For a voice-choice request, query the selected profile's account with `GET https://api.elevenlabs.io/v2/voices?page_size=100&voice_type=default`; the `voice_type=default` filter keeps the shared-chat list away from private/workspace/cloned names. Follow `has_more` with `next_page_token` until complete, deduplicate by voice ID, and reconcile any `total_count` separately rather than treating the first page as all voices. Do not persist raw catalog responses or private previews.
7. Read the current `tts.elevenlabs.voice_id`, map it to the retrieved public name, and offer a concise subset of voice choices in speakable prose. On an owner-selected voice, preserve the exact voice ID from that catalog, make a mode-0600 backup of the selected profile's config, then use `hermes config set tts.elevenlabs.voice_id <catalog-id>` and read it back with `hermes config get tts.elevenlabs.voice_id`; run `hermes config check` without including secret values in the report. Config read-back proves the saved selection, not that the already-running Discord gateway switched voices. Treat accent/gender/age as provider tags, not measurements; avoid paid synthesis merely to preview a choice.
8. Keep a real synthesis sample separate: use the applicable named authority, one non-sensitive test sentence, an exact voice/model, a bounded request count and a declared text-character cap. State that credits apply and that a character limit is not a currency cap. Do not send session history, private replies or a paid 'automatic preview' merely because a key was saved or a provider dropdown changed.
9. After an actual authorized render, verify returned audio type, nonempty bytes and decoder validity, then exercise the intended playback path. A catalog returning 200 is only read-access evidence; a generated MP3 still does not prove the Jarvis interface is installed or using that engine.

For fixtures, assert that a synthetic 401 `missing_permissions` on models does not skip the voice check or become an invalid-key diagnosis. Include a fake error message containing a synthetic key and assert it is absent from the serialized report. These are test fixtures, not substitutes for a successful real-provider result.

## Engine selection

One variable selects the mode; defaults are filled in per mode so the operator sets
the key and nothing else.

| Mode | Endpoints | Needs a key |
|---|---|---|
| `browser` (default) | none — page uses its own engines | no |
| `hosted` | your own whisper + speech endpoints | no, for a local engine |
| `groq` | `api.groq.com/openai/v1/audio/transcriptions` (`whisper-large-v3`), `.../audio/speech` (`canopylabs/orpheus-v1-english`) | yes, `GROQ_API_KEY` |
| `elevenlabs` | synthesis only: `api.elevenlabs.io/v1` base, voice id in the path | yes, `ELEVENLABS_API_KEY` (header `xi-api-key`) |

A mixed deployment is normal and is what most operators actually want: Groq hosts
Whisper for input, ElevenLabs speaks for output. Model it as two independent
directions with their own engine, endpoint, model, voice and key — not as one
`engine` value that must cover both.

### A provider's model list decays under you — read it live

A hard-coded default can point at a retired model, and then every request 400s while
`status` still reports the engine ready because the *configuration* is valid. Check
the live catalogue using the target service's own authorized credential before pinning anything, and re-check it when speech suddenly stops working with a correct-looking key. Treat a catalog HTTP 401/403 as an unresolved account/route diagnostic: record only status and safe error category, make one bounded recheck when appropriate, and do not infer that a sibling application's credential, entitlement, or working speech path transfers to this service. A catalog 200 establishes listing access only; synthesis, decoded audio and intended playback require separate tests:

```sh
curl -s https://api.groq.com/openai/v1/models -H "Authorization: Bearer $K" \
  | python3 -c "import json,sys;[print(m['id']) for m in json.load(sys.stdin)['data']]"
```

Constraints that bite on Groq, each of which produced a silent 400 in this shape:

| Constraint | Symptom | Fix |
|---|---|---|
| `playai-tts` decommissioned | every spoken reply 400s, STT fine | use `canopylabs/orpheus-v1-english` |
| Orpheus accepts only `response_format: wav` | 400 `response_format must be one of [wav]` | pick the format **per engine**, not one global constant |
| Orpheus voices are a fixed set | 400 `voice must be one of …` | offer a dropdown of the real set |
| Orpheus voice names are bare words | `Fritz-PlayAI`-style capitalised names fail | `autumn diana hannah austin daniel troy` |

Pin the corrected default with a test asserting the model string is *not* a known
retired one and the format matches the engine, or the same default comes back quietly.

## Rules that keep it honest

- **Validate at startup, resolve per request.** An unknown mode or a `hosted` mode
  with no endpoint is a startup error naming the variable, not a silent downgrade to
  the browser. But do **not freeze the resolved config on the app state**: the
  console can change the engine, the URLs and the key, and a frozen copy means the
  UI reports success while every request still uses the old value until a restart.
  Re-read the environment per request (a handful of reads, microseconds) and return
  `{engine: "misconfigured", error}` from `status` instead of failing the route, so
  the operator sees the problem in the UI that caused it.
- **Every speech setting must be editable in the console.** An engine that can only
  be selected by exporting a variable and restarting is not configured, it is
  hardcoded. Ship an engine select plus the transcription and speech URLs in the
  settings pane, saved through the same live store as an API key so a change applies
  on the next request. Model choice, engine and endpoint are configuration; only an
  API key is a secret — the two belong in **separate** sections of the UI, and the
  secrets list must not enumerate the config names or every field renders twice.
- **Groq is a key, not a URL.** Choosing the `groq` engine and pasting
  `GROQ_API_KEY` is the whole setup; there is no address for the operator to look up.
  Say that in the UI copy, or people go hunting for an endpoint that does not exist.
- **A voice is a choice the operator makes, in a dropdown.** Report the voices the
  engine actually accepts from `status` and render them as a select; a free-text
  field lets the operator save a value the engine will reject on the next reply.
  A custom value already configured must still appear (marked as current) instead of
  being silently replaced by the first option. Where the engine uses the OS voice
  (browser mode), disable the picker and say why rather than offering a list that
  does nothing. Pair it with a **Test** button that calls the real speak route *and
  plays the bytes back* — fetching the audio and discarding it proves nothing about
  the voice.
- **Never return or log the key.** `status` carries `key_env` (the variable *name*)
  and `key_present` (a bool). Assert on the serialized status in a test: it must not
  contain the key value.
- **Send auth only when a key is configured.** An empty `Authorization: Bearer` makes
  some self-hosted engines reject an otherwise valid request.
- **Own the error vocabulary** so the UI can branch and the operator knows who must
  act: `voice_not_configured` / `voice_key_missing` / `voice_misconfigured` → **503**
  (the deployment is broken; retrying will not help), `voice_bad_audio` → **400**,
  upstream failure exposed as **502** with a coarse provider/status category. Do not forward even a clipped raw upstream body: it can echo credentials or private input.
- **Bound both directions** or the deployment becomes a free transcription proxy:
  cap the upload at a few MiB by container, cap spoken text at a few thousand chars,
  and reject locally before spending an upstream call.
- **Tests that mutate process env must serialise.** Env is process-global and Rust
  runs tests in threads, so one test's `clear()` wipes another's setup and the
  failure looks like a logic bug. Guard every env-touching test with a shared
  `Mutex` held for the whole body, and expose it at crate level so every module that
  touches env takes the *same* lock — a private per-module lock still collides.

## Proving it, not asserting it

Unit tests on config resolution prove nothing about the wire format. Spell the
contract down with a loopback double and assert what the *engine* received:

- A tiny `http.server` double that serves both endpoints and writes a JSON record of
  each request (auth header present?, content type, byte count, multipart part names,
  filename, model value).
- One test that drives the real client against it and asserts the parts and values —
  this is what catches "the model was sent but the file part was empty".
- Guard the double with an assertion on its own record, so a broken double fails
  instead of making every route test pass vacuously.
- Then exercise the **routes** with `curl` against the live server and confirm both
  the response and the double's record. A 200 with an empty body passes a status
  check and fails the user.

### A real whisper, and speech to feed it

`scripts/whisper-server.py` is a working OpenAI-compatible transcription server —
stdlib HTTP plus `faster_whisper`, no web stack to install. Run it, point `hosted` at
it, and one model serves every user of the deployment:

```sh
python3 scripts/whisper-server.py --port 9000 --model tiny.en
export ZEON_VOICE_ENGINE=hosted
export ZEON_STT_URL=http://127.0.0.1:9000/v1/audio/transcriptions
curl -s localhost:9000/health    # {"ready": true, ...}
```

Serve immediately and load the model in a background thread, answering `/health`
with `ready: false` while it warms — otherwise the port looks dead during a 20 s load
and you go debugging a process that is working correctly.

Then prove transcription with real audio rather than a hand-written fixture, which
cannot catch a container or sample-rate mismatch:

```sh
espeak -s 140 -w /tmp/speech.wav "the quick brown fox jumps over the lazy dog"
ffmpeg -y -i /tmp/speech.wav -ar 16000 -ac 1 -c:a libopus /tmp/speech.webm
curl -s -F "file=@/tmp/speech.webm" -F "model=whisper-1" \
  http://127.0.0.1:9000/v1/audio/transcriptions
```

`espeak` and `ffmpeg` are usually already installed; `-w` writes a WAV with no audio
device and no microphone permission. Expect a **near-miss transcript** from
`tiny.en` ("round" for "brown", a dropped plural) — that is the model, and it is a
pass. The failure mode to reject is empty text, a truncated upload or a 400 on the
container, not a misheard word.

## UI side

- Fetch `status` on load and label the control from it (`STT: groq`,
  `STT: whisper-large-v3`, `STT: browser`) — never a static "checking".
- When nothing is usable, do **not** paint the control as unavailable. A blocked mic
  is usually one environment variable away from working, and speech *output* still
  functions, so "unavailable" overstates it. Label the state and the action
  (`STT: click to set up`), keep the measured reason in the tooltip
  (`isSecureContext`, the engine, the variable name), and make clicking it explain
  itself instead of doing nothing.
- Prefer the server engine whenever `stt.ready`; fall back to the browser engine only
  when it is not configured *and* the page is a secure context.
- For speech playback tap the `<audio>` element into an `AnalyserNode` so the
  visualiser moves to the real waveform, and keep the browser's `speechSynthesis` as
  the fallback when the server call fails mid-flight.
