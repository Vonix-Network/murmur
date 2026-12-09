# Speech out (TTS) and voice lanes

## The reload trap (fixed — do not regress)
A page that has just loaded has **no user activation** and **no voices yet**:

- `speechSynthesis.speak()` fires `SpeechSynthesisErrorEvent.error = 'not-allowed'`.
- `getVoices()` returns `[]` until `voiceschanged` fires.
- `cancel()` immediately followed by `speak()` in the same tick leaves the queue stalled.

`speak()` therefore waits for voices (one retry), resumes a paused queue, defers the `speak()` call
~40 ms after `cancel()`, and verifies `onstart` within 900 ms. If nothing started it holds the text
in `pendingSpeech`, arms a one-shot `pointerdown`/`keydown` primer that speaks a silent utterance,
and replays the held line. The same text is never spoken twice inside 10 s.

Diagnostics: `window.__speechLog()` → `spoken|blocked|deduped|primed|error|waiting-for-voices`.

## Reports must not replay on reload
`refreshAgents()` announces a finished report only if it finished **after** `S.bootAt`; older ones
are recorded with `{quiet:true}` (badge and card yes, voice no). Keys persist in
`localStorage['jarvis.seenReports']` (last 300). Without this, every reload narrated half an hour of
old agent reports while the transcript showed only the last 24 messages — which reads exactly as
"Jarvis is talking about things that are not on screen".

## Wake word and follow-up
- Edge engine: one continuous session per utterance; the phrase is matched inside it so words
  spoken after "hey Jarvis" are not lost. Finalises on a 1.3 s pause.
- Whisper engine: local VAD slices utterances, whisper transcribes, `jarvis` is matched on text.
- Follow-up window (`Follow-up 3s` pill) accepts a command with no wake phrase; it opens on
  utterance end, including after the spoken ack.
- One engine owns the microphone: `wakeStop()` runs before any push-to-talk capture.

## Voice selection
`config.voice.preferred` (Microsoft George / Daniel / Ryan / David) → `pickVoice()`; rate and pitch
are user-overridable and persisted in `localStorage['jarvis.settings']`.

## Not a bug
"microphone unavailable: Permission denied" in a remote-debug/automation browser is expected — that
context has no mic grant. Judge voice work on the state machine, not on that line.
