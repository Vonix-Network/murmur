# Speech engines for a browser-hosted voice UI

## Comparison

| Lane | Engine | Latency | Audio leaves the machine | Notes |
|---|---|---|---|---|
| STT (fast) | Web Speech `SpeechRecognition` (Edge/Chromium) | instant, streaming | yes — vendor recognition service | free, no key; mishears proper nouns; sessions expire on silence |
| STT (private) | whisper `base.en` q8, ONNX/WASM via `@huggingface/transformers` | **6.7 s per 5.4 s of speech** steady state, 10.3 s cold, CPU | no | free, no binary; first load downloads the model (~75 MB) and the browser caches it |
| TTS | `speechSynthesis` + installed OS voices | immediate | no | free; Windows SAPI voices are the classic ones, not the vendor's neural read-aloud voices |

Report the local-STT number as it is. A voice UI that hides a 7 s transcription behind a spinner feels broken; saying "local, private, about twice realtime" is the honest trade. `tiny.en` trades accuracy for speed if latency matters more than names.

## Local whisper in the browser (no native binary)

```js
const pkg = await import('https://cdn.jsdelivr.net/npm/@huggingface/transformers@<ver>');
pkg.env.allowLocalModels = false;
pkg.env.useBrowserCache = true;
const asr = await pkg.pipeline('automatic-speech-recognition', 'onnx-community/whisper-base.en', { dtype: 'q8' });
```

- Feed `Float32Array` audio at **16 kHz mono**. Open the capture context with `new AudioContext({ sampleRate: 16000 })` and a `ScriptProcessorNode`, then resample if the device ignores the request.
- **English-only checkpoints (`.en`) reject `language` and `task`** with `Cannot specify task or language for an English-only model`. Pass them only for multilingual checkpoints.
- Keep a muted `GainNode` (`gain.value = 0`) between the processor and the destination or some builds never fire `onaudioprocess`.
- Warm the model on first use and show progress (`progress_callback` gives `loaded/total`); treat the first transcription as warm-up and do not benchmark it.
- A local model plus a VAD loop removes the browser recogniser from the wake path entirely: slice each utterance on energy (adaptive floor: `noise*3`, ~800 ms silence, 15 s cap), transcribe, then match the wake phrase in the text.

## Windows Smart App Control and prebuilt binaries

Prebuilt unsigned inference binaries (e.g. a `whisper-cli.exe` release zip) can be refused at exec with `An Application Control policy has blocked this file`. Detect it by launching the binary through PowerShell rather than bash — bash additionally reports `Permission denied` for a plain exec-bit problem, which hides the policy message.

When a host enforces this, use an in-browser WASM/ONNX runtime for local ML. Do not attempt to defeat the policy; the browser is signed and allowed, the model weights are just data. Do not leave the blocked download on disk — reclaim the space and say what was blocked.

## Wiring the toggle

- Keep the choice in persisted settings (`stt: 'whisper' | 'edge'`), render it as a header pill with the live sub-state (`loading 42%`, `transcribing`, `error`), and re-arm the wake lane after switching.
- Switching engines must stop the current capture first; stale recognition sessions from the previous engine keep the mic busy.
- Fall back with a visible message when the local runtime fails to load (offline, CDN blocked) instead of silently degrading to no microphone.
