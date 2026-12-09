---
name: local-speech-engine-selection
description: Use when picking local TTS/STT engines by measurement.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/local-speech-engine-selection sha256:6bc55fc3b2a4afdf; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: category, platforms -->
# Local speech engine selection

## When to Use

- Picking a TTS or STT engine to run on this machine.
- Asked whether some engine "would be better" than what is already wired.
- Any request that couples speech quality with "on CPU only" or "on this device".

The deliverable is a **measured real-time factor on the actual host**, not a
feature comparison from vendor pages.

## Establish host AND code location before researching any model

Answer both questions first, and do not start engine research until they are settled:

1. **Which machine will run inference?** Read its real hardware.
2. **Which machine runs the product code that will call it?** They are frequently not the
   same box, and the split changes the entire design.

A product service can live on a small VPS while inference belongs on a workstation, because
inference needs cores the VPS does not have. Researching engines against the wrong machine
produces a benchmark that answers nobody's question, and the owner will have to correct you
more than once. When a request names an engine and a machine, state the split back before
measuring: "model runs here, product runs there, connected by X".

Also read the *product* host's headroom, not just the inference host's: cores, RAM, and swap.
A box already swapping is not a candidate for hosting a model, whatever its disk says.

Hardware decides everything. Read it before researching models.

```bash
nvidia-smi --query-gpu=name,memory.total --format=csv 2>/dev/null || echo NO_NVIDIA
lscpu | grep -E 'Model name|^CPU\(s\)|Core'
grep -o -m1 -E 'avx2|avx512f' /proc/cpuinfo | sort -u   # SIMD width changes inference speed a lot
free -g | awk 'NR==2{print $2" GB"}'
```

A model that needs CUDA cannot run on integrated graphics, and no amount of
tuning fixes it. Confirm the accelerator exists before spending time on
downloads — an NVIDIA-only model on an Intel iGPU is a dead end at the hardware
layer, not a build problem.

A reference engine being CUDA-only does not make the *model* impossible on CPU: check for a
community runtime port (a llama.cpp-derived build, an ONNX export) before reporting "cannot
run here". Report the real verdict — portable but too slow — rather than impossibility, and
back it with a measured RTF.

## Direction first: TTS and STT do not compete

Text-to-speech and speech-to-text sit at opposite ends of a voice pipeline.
Asking whether a TTS model beats Whisper is a category error — answer the
direction actually asked, and say so plainly when the question crossed them.

## In a conversational loop, STT is usually the binding constraint

For a live voice agent, measure **both** directions. Synthesis RTF is the number people ask
about, but transcription is often what actually blows the turn budget: a responsive TTS at
0.08 RTF can sit beside an STT that needs 4–5 s per utterance, and then the pool/turn interval
is set by STT.

- Time STT the same way — wall clock ÷ audio duration — and **separate model load from
  inference**. A per-utterance cost of several seconds is usually dominated by reloading the
  model, not by the audio.
- A one-shot CLI invocation per utterance is the trap: it pays load time every round. Say
  plainly that a **warm, resident** process is required, and quote the cold and warm numbers
  so the owner can see how much of the budget is load.
- If a fixed interval (a "pool every N seconds" design) is shorter than measured STT p95, the
  queue grows without bound. Report p95 against the interval and renegotiate the interval
  rather than silently overrunning it.

## The measurement

Real-time factor is the only number that matters for live speech:
**RTF = wall-clock seconds to synthesise ÷ seconds of audio produced.** Below
1.0 is faster than real time; above 1.0 cannot keep up with a live conversation,
regardless of quality.

Measure it yourself against one fixed sentence so runs are comparable:

1. Build a throwaway venv in the scratch dir. A plain `pip install` may resolve
   into a transient environment that is pruned before you call it, so the import
   then fails with nothing to show for it. `python -m venv <scratch>/ttsprobe`
   makes the install addressable.
2. Record load time separately from synthesis time — a 50 s cold load is fine for
   a server and fatal for a CLI one-shot, and folding them together hides which.
3. Time wall-clock around the generate call, then read the produced audio's
   duration (`wave.getnframes()/getframerate()` for wav; ffprobe otherwise).
4. Force CPU and set threads to the **physical** core count
   (`torch.set_num_threads(N)`), because libraries default high and hyperthreads
   rarely help these models.
5. Report RTF, realtime multiple, peak RAM, and the model's on-disk size.

Pin the sentence across engines so numbers are only about the engine.

## Vendor RTF claims are optimistic — treat them as an upper bound

Published figures routinely assume a faster CPU, more cores, or different
precision than the machine in front of you, and several do not state the CPU
model at all. One vendor claim of "3× realtime on 8 cores" measured ~6× slower
than claimed on a 6-core laptop. Never relay a vendor number as if it were
measured here; run it, or label it explicitly as the vendor's claim.

## Emotion and expressiveness cost exactly what a weak CPU cannot pay

Controllable emotion (emotion tags, exaggeration dials, intensity vectors) is
implemented as a larger autoregressive model with conditioning. That is the
worst case for CPU inference: it is sequential, so extra cores do not rescue it.
Expect a small emotional model to land at RTF 5–20 on two cores — measured, not
estimated — while a non-emotional neural model of similar perceived quality sits
near RTF 0.08.

The honest conclusion to bring the owner is a trade table, not a single winner:
"fastest good-sounding", "best quality at usable speed", "emotion at unusable
speed". Do not promise emotion on CPU from hardware that cannot feed it; offer
the GPU path or a smaller non-emotional voice instead.

## Tiers worth measuring, cheapest first

| Class | Typical RTF (2-core CPU) | Quality | Notes |
| --- | --- | --- | --- |
| Formant/synthesised (`espeak-ng`) | ~0.007 | Robotic | Always available, useful only as a last resort |
| Small neural VITS (`piper`) | ~0.08 | Natural | ~60 MB model, loads in ~2 s, the practical offline default |
| Streaming neural (`pocket-tts` and similar) | ~0.5–0.6 | Better prosody | Ships a built-in voice catalog; cloning may need gated weights |
| Emotion-tagged autoregressive | ~5–20 | Expressive | Live use not viable on 2 cores |
| GPU-only large model | n/a | Best | Requires CUDA; not a CPU option at all |

Measure inside these bands; the exact figure changes with model size and cores.

**Parameter count does not predict speed within a vendor family.** A larger newer model can
beat a smaller older one when the newer one replaced a costly decode path (a new codec, fewer
sequential steps). Benchmark the actual pair instead of ordering candidates by size, and do not
assume a version bump means faster.

**Voice quality tier can dominate an engine's own speed.** For a VITS-family engine, a `medium`
voice can run an order of magnitude faster than a `high` voice of the same family. Pick the tier
by use: `medium` for a live loop, `high` for narration only.

**A local engine can be faster in wall-clock than a cloud call.** Compare the two
before recommending the cloud on quality alone: a small local VITS synthesised a
sentence in ~386 ms while the hosted API that sounds better took ~1.2 s for the
same text, because the round trip is network-bound rather than compute-bound. So
the real trade is "about three times the latency for better quality", not "slow
local versus instant cloud" — which is often a bad trade for a conversational
loop and a good one for narration. State the latency cost explicitly instead of
letting the owner assume local is the slow option.

## Pitfalls that cost a session

- **PyPI name collisions.** A dependency named in code may resolve to an
  unrelated package on the index. Symptom: an attribute the library requires
  exists as `None`, and the loader crashes with `'NoneType' object is not
  callable`. Check `pip show <name>` provenance and prefer the vendor-prefixed
  distribution name.
- **Python version pins.** Newer local speech packages commonly cap below the
  newest interpreter (`<3.14`). Do not give up when the install refuses: install
  a matching interpreter without sudo (`uv venv --python 3.12 <path>` is the
  cheapest route), then install inside it.
- **Headerless raw audio.** Some APIs return `audio/L16; rate=24000` — signed
  16-bit LE PCM with no header. Browsers cannot play it and a naive client
  writing it to `.wav` produces an unopenable file. Prepend a WAV header or set
  an output format that returns a real container.
- **Error bodies written into audio files.** A `curl --output` without
  `--fail-with-body` writes the JSON error into the `.pcm`/`.mp3`, producing a
  silent zero-length clip that looks like a model failure. Always use
  `--fail-with-body` and check the content type before decoding.
- **Case-sensitive voice identifiers.** Some engines interpolate the voice name
  straight into a prompt, so `ananya` and `Ananya` are different requests and
  only one is valid. Persist and send the exact identifier.
- **Gated weights for cloning.** Voice-cloning paths often need accepted terms
  and an authenticated local login; a built-in voice catalog usually still
  works. Fall back to a catalog voice to get a measurement rather than treating
  the gate as a model failure.

## Reporting

Give the owner a table of engines with: local or cloud, wall time, RTF, voices
available, whether emotion is supported, and a one-word verdict. Then state the
recommendation with its reason and the honest caveat. If a candidate could not be
measured, say which and why rather than omitting it or guessing its number.
