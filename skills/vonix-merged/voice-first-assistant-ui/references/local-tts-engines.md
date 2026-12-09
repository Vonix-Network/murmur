# Choosing a local (CPU-only) TTS engine

Use when the owner asks for local/offline speech, or asks which of several TTS engines is
"better" — especially when the constraint is **CPU-only** and the wish list includes
**emotional or expressive** delivery. Those two requirements conflict, and the conflict is
measurable rather than a matter of taste.

## Separate the directions before comparing anything

TTS and STT are opposite ends of the pipeline. A question that names both ("would this beat
Whisper and Whistle") is usually asking about one of them; confirm which before researching.
Comparing a synthesis model against transcription models produces a confident, useless answer.

Also separate **cloud** from **local**. A model that needs a CUDA device is not a local option
on a machine without one, however small its weights are. Check the host before evaluating:

```bash
nvidia-smi --query-gpu=name,memory.total --format=csv 2>/dev/null || echo NO_NVIDIA
lspci | grep -iE 'vga|3d|display'; nproc; free -g | head -2
```

A 2.5B-parameter model that documents "NVIDIA GPU, CUDA 12.8, ~9 GB VRAM at one seat" cannot
run on integrated graphics, and no amount of quantization changes the absence of a device.

## Measure, never repeat the vendor's realtime figure

Published realtime claims are taken on hardware and thread counts that are frequently not
disclosed, and they miss by multiples. Measure RTF (real time factor = wall clock ÷ seconds
of audio produced) on the actual host, with the thread count the host actually has:

```python
import time, wave
TEXT = "Zeon online. I am genuinely pleased to hear from you."
t0 = time.time(); <load model>; load = time.time() - t0
t1 = time.time(); <synthesise to WAV>; gen = time.time() - t1
w = wave.open("out.wav"); dur = w.getnframes() / w.getframerate()
print(f"load {load:.1f}s  RTF {gen/dur:.2f}  ({dur/gen:.2f}x realtime)")
```

Report **load time separately from steady-state**. A 2 s load on a long-running server is
irrelevant; on a per-request CLI it doubles the perceived latency. Discard the first run.

Raise this before recommending anything: a measured RTF above ~1.0 is slower than speech and
is disqualified for a live voice loop, regardless of how good the samples sound.

## Measured on a 2-physical-core Skylake-U, no GPU (Intel HD 520, 15 GB shared RAM)

Same sentence, 24 kHz-class output. Treat as a shape, re-measure per host.

| Engine | Type | Load | RTF | Realtime | Emotion control |
|---|---|---|---|---|---|
| espeak-ng | formant | ~0 | 0.007 | 136× | no |
| Piper `en_GB-alan-medium` | neural VITS, ONNX | ~0.8 s | 0.068 | **14.6×** | no |
| Piper `en_US-amy-medium` | neural VITS, ONNX | ~0.9 s | 0.076–0.10 | 10–13× | no |
| Piper `en_US-lessac-high` (high tier) | neural VITS, ONNX | ~0.8 s | 0.53–0.9 | 1.1–1.9× | no |
| Kokoro-82M v1.0 (onnx, `af_heart`) | neural, 82M | ~6.5 s | 0.76 | 1.3× | no |
| LFM3-Audio-2B Q4_K_M (llama.cpp `llama-tts`) | neural, 2B | ~1.2 s prompt | 1.84 | 0.54× | no (female/male only) |
| LFM2.5-Audio-1.5B Q4_0 (Liquid runner) | neural, 1.5B | ~1.2 s | 2.47 | 0.41× | no (named voice via system prompt) |
| Pocket-TTS (Kyutai) | neural, 100M | ~13 s | 0.57 | 1.8× | no (27 named voices) |
| KittenTTS 2 | neural LM, 1.7B | ~54 s | **19.7** | 0.05× | yes (`[excited]`, `(((emphasis)))`) |
| NeuTTS-2E (torch bf16, ONNX int8 codec) | neural LM, 236M | ~5 s | **5.3–6.5** | 0.18× | yes (7 named emotion tags, 4 fixed speakers) |
| Chatterbox Nano | neural, 110M | not measured here | — | — | yes (`exaggeration`) |
| Maya 2 Native Q4_K_M (community GGUF) | neural, 2.5B | ~0.9 s | **19.2** | 0.05× | yes (emotion tags) |
| Maya 2 Native Q8_0 (community GGUF) | neural, 2.5B | ~1.6 s | **40.6** | 0.02× | yes (emotion tags) |
| Maya 2 Native (reference engine) | neural, 2.5B | n/a | n/a | n/a | yes (emotion tags) — **needs CUDA** |

Longer paragraph (25 words) rather than one short sentence amplifies the gap: on the same
host Piper stayed at 0.07–0.11 RTF while LFM3-Audio-2B drifted to 1.84 and Maya 2 Q4_K_M to
19.2. Autoregressive frame-by-frame models degrade super-linearly on 2 cores; a VITS model
barely moves. Measure with a realistic reply length, not one short clause.

Conclusion the numbers force: **on CPU-only hardware you get natural delivery or emotional
control, not both.** Emotion control is an autoregressive property, and the model that carries
it is exactly the one a CPU cannot feed. KittenTTS 2 with real `[excited]` tags took 104 s to
produce 5.3 s of audio — a working model with an unusable deployment.

## Practical guidance by need

| Need | Choice |
|---|---|
| Fastest acceptable offline voice | **Piper** — an order of magnitude faster than the neural alternatives, ordinary WAV out, one 63 MB ONNX file per voice |
| Best prosody that still beats realtime | **Kokoro-82M** — 1.3× realtime, 54 voices (`af_*`/`am_*`/`bf_*`/`bm_*`), 311 MB onnx + 27 MB voice bin |

**Owner pick (Vonix): Kokoro `af_heart`** — chosen by listening, over Piper `en_GB-alan-medium`
and the LFM/Maya options. When choosing a local voice for a conversational surface here, start
from Kokoro `af_heart` and only fall back to Piper when the ~2.4 s wife-clock per reply is too
much. Do not re-litigate the choice on benchmark grounds alone; the owner judged naturalness.
| Emotional / expressive | Not viable CPU-only at usable speed. Use a cloud engine, or accept a GPU. |
| Indic / multilingual with native accent | Maya 2 Native family (Apache-2.0 weights), cloud or CUDA host |
| Last-resort emergency only | espeak-ng — instant, but audibly synthetic |

## Engine-specific facts worth knowing before wiring

- **A CUDA-only reference engine usually has a community llama.cpp port — measure it before
  declaring the model impossible.** Maya 2 Native's official stack hard-requires an NVIDIA GPU
  (CUDA 12.8, ~9.2 GB peak), but a fork of llama.cpp (ROCmFPX) carries `maya2` plus a
  `llama-tts` target built around ggml, and a mirrored GGUF set exists. Building that fork and
  running it needs no Python and no CUDA, and it does produce correct audio — on this 2-core
  host at RTF 19–41. So the honest verdict is "portable but far too slow here", not "cannot
  run". Build `--target llama-tts` with `-j 1`: parallel g++ OOM-kills `cc1plus` on 15 GB when
  the unity build and mtmd compile together.
- **Newer-model-is-faster is not a safe assumption within one vendor family.** LFM3-Audio-2B
  (2B, new in-house codec) measured RTF 1.84 while LFM2.5-Audio-1.5B (1.5B, older Mimi codec
  plus a separate vocoder pass) measured 2.47 on the same cores. Fewer parameters lost to a
  cheaper decode path. Benchmark the pair instead of picking by parameter count.
- **Piper voice quality tier dominates its speed.** `medium` voices run at 0.068–0.10 RTF;
  `high` voices of the same family (22.05 kHz, 109 MB+) drop to 0.53–0.9 — a 7–10× cost for a
  modest fidelity gain. Pick `medium` for a live loop and `high` only for narration.
- **Piper** emits normal WAV at 22.05 kHz. Voice files are `<name>.onnx` + `<name>.onnx.json`,
downloadable directly from `rhasspy/piper-voices` on HuggingFace; the library's own downloader
helper has version-dependent breakage, so fetching the pair with `curl -O` is more reliable.
- **Pocket-TTS** needs an `audio_conditioning` state for every request. Without accepted weight
terms only its built-in catalog works (`model.get_state_for_audio_prompt("george")`); passing a
path to a local WAV throws `VOICE_CLONING_UNSUPPORTED`. Use a catalog voice id, not a file.
- **KittenTTS** ships two bindings with different APIs: the ONNX classes expose
`generate(text, voice)` returning a NumPy array, while the C++ package exposes
`generate_to_file`. Check `dir()` rather than assuming symmetry.
- **NeuTTS-2E weights are gated** (`neuphonic/neutts-2e`, `neuphonic/neucodec`, and the
official `{q4,q8}-gguf` repos all 401 anonymously; "gated: auto" — an HF account must accept
conditions once). Without an account, byte-identical ungated mirrors exist (`suryatmodulus/neutts-2e`
backbone, `TamPham92/neucodec-onnx-decoder-int8` codec); download locally and load by local path —
`NeuTTS2E(backbone_repo=<dir>, codec_repo=<file.onnx>)`. Cross-hash two mirrors before trusting one,
and pin `torchao<0.14` (torchtune 0.6.1 imports `torchao.dtypes.nf4tensor`, removed in torchao 0.18).
Speaker refs (`emily/paul/sophie/steven` `.pt`) ship inside the wheel. Measured on 2 Skylake cores:
RTF 5.3–6.5 — fastest *emotional* CPU option on this host, still far above the 1.0 live-loop line.
- **Chatterbox** requires `resemble-perth`, which collides on PyPI with an unrelated `perth`
package — installing the bare name yields `PerthImplicitWatermarker is None` and the loader
crashes. Install `resemble-perth` and verify the attribute resolves. Every output is watermarked
with no opt-out.
- **NeuTTS-2E** is the closest documented match to "emotional on a CPU": ~125M active params,
four fixed speakers (`emily`, `paul`, `sophie`, `steven`), and seven emotions passed as a
single argument (`neutral`, `happy`, `sad`, `angry`, `surprised`, `fearful`, `disgusted`),
with a published target of RTF ~2 on **2 CPU threads**. Treat the target as unverified until
measured. Its blocker is packaging rather than capability — it declares
`python_requires >=3.10,<3.14`, so on a host whose system Python is newer, install a matching
interpreter in a venv (`uv venv --python 3.12 <dir>`) instead of reporting the engine as
unavailable. It watermarks every output (Perth) with no opt-out.
- **Maya 2** returns **headerless raw PCM** (`audio/L16; rate=24000; channels=1`), not a
container; a browser cannot decode it directly. Also `curl --output` without `--fail-with-body`
writes the JSON error body into the `.pcm`, producing a silent 0-second clip that reads as
"audio came back empty" rather than as an auth error.

## Wiring a fallback engine into an existing voice service

- A TTS provider that differs from OpenAI's speech API cannot ride a generic `hosted` base-URL
slot. Model it as a distinct engine variant when **any** of header, path, or body shape differs.
- Return a container the client can already play. A raw-PCM engine needs a WAV header
prepended server-side (44-byte RIFF header) rather than client-side decoding.
- Keep the offline engine reachable when the cloud key is absent — that is the entire point.
Report which engine actually answered; do not silently swap and then report the cloud one.

## Benchmark harness pitfall

`pip install` reporting success does not mean the module imports. Managed or transient Python
environments can install into a prefix that is later pruned or is not on the interpreter path,
leaving a package listed by `pip list` and absent to `import`. Build a real venv for the probe:

```bash
python3 -m venv /tmp/ttsprobe && /tmp/ttsprobe/bin/pip install <engine>
/tmp/ttsprobe/bin/python -c "import <engine>; print('ok')"
```

Verify the import before writing any benchmark code, or the first "failure" you chase will be
environmental rather than a defect in the engine. Also pin a compatible interpreter: several
TTS packages declare `<3.14`, and the install refuses with a Python-version error whose tail
reads like a missing package.
