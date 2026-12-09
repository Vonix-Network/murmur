# Discord voice receive under DAVE — stack choice and architecture

Depth for choosing and wiring a voice-receive stack now that DAVE (E2EE) is mandatory on
non-stage voice channels. Everything here was verified against crate/package sources, not
vendor summaries.

## Decision table

| Stack | DAVE receive | Verdict |
|---|---|---|
| **Rust: `songbird` 0.6+ with `receive` + `driver` features** | Yes — built in. The release that added DAVE names it in its own changelog as mandatory since 2026. | **Preferred for a new build.** Decrypts *and* decodes to PCM in one pass; no monkey-patching. |
| Rust: `davey` crate directly | Yes — pure Rust (OpenMLS). | This is the DAVE core songbird integrates against. The npm and PyPI packages named `davey` are bindings **wrapped around this same Rust crate** — so "go Rust" costs no capability for a Discord bot. |
| Python: `discord-ext-voice-recv` | **No.** Receive path predates DAVE and had no release since mid-2025. | Works only with hand-written decryption patched in front of the Opus decoder. Fragile; several private internals must be replaced. |
| Python: py-cord with a receive-DAVE branch | Partial/experimental | Depends on an unmerged pull request. Not a stable base for production. |
| Any client advertising `max_dave_protocol_version = 0` | N/A | Refused with close code **4017**. Not an option. |
| Discord's C++ `libdave` | Yes | Correct but C++; no maintained `-rs` wrapper crate exists on crates.io. Use `davey`. |

## Songbird: the driverless unlock (important)

Songbird can run **driverless** — build a `ConnectionInfo` from *any* gateway and it runs just
the voice driver. The struct is six fields:

```rust
pub struct ConnectionInfo {
    pub channel_id: ChannelId,
    pub endpoint: String,      // voice WS gateway URL
    pub guild_id: GuildId,
    pub session_id: String,
    pub token: String,         // ephemeral voice token
    pub user_id: UserId,
}
```

Why this matters: an existing gateway process (another runtime, another host) can own the
Discord gateway session and hand these six fields over any private transport. **The voice
WebSocket is separate from the main gateway WebSocket**, so one gateway session plus one voice
session is a legal split — and it lets you put audio inference on a different machine from the
product engine.

## The trap: exactly one owner of voice state

A bot can occupy **only one voice channel at a time**. If your gateway also issues
`Update Voice State` while a sidecar joins directly, the two kick each other out of the
channel indefinitely.

Pick one owner:

- **Gateway-owned, driverless audio (recommended).** The gateway joins, assembles
  `ConnectionInfo` from `VOICE_SERVER_UPDATE` + `VOICE_STATE_UPDATE`, and passes it to the
  audio host. That host never touches the main gateway. Single owner, no conflict.
- **Not** a second gateway on the same token from another process. That is the fighting
  configuration.

Corollary when reading code: a hand-rolled gateway that discards unknown opcodes will appear
to "support" voice while silently dropping both events you need. Confirm the two event types
are actually parsed before building on the gateway.

## Songbird receive API (shape)

```rust
pub enum DecodeMode {
    Pass,     // raw packets, no CPU work
    Decrypt,  // decrypt packet body only
    Decode,   // decrypt + decode, loss-aware  <-- what STT wants
}

pub struct DecodeConfig {
    pub channels: Channels,       // Mono | Stereo (default Stereo)
    pub sample_rate: SampleRate,  // default 48 kHz
}

pub struct VoiceData {
    pub packet: Option<RtpData>,
    pub decoded_voice: Option<Vec<i16>>, // 20 ms i16 PCM; None when not decoding
}
```

- Use **`DecodeMode::Decode` + `Channels::Mono`**: halves buffer traffic and removes a downmix
  step, since STT wants mono anyway.
- `VoiceTick` fires **every 20 ms** per live user with **frame-aligned** PCM. Feed VAD from it
  directly — this avoids the entire class of misaligned-buffer RMS bug that a raw byte-stream
  sink forces you to handle.
- **Map SSRC to user via `SpeakingStateUpdate`.** RT(C)P packets carry no user id, so without
  that mapping you get correctly-segmented audio you cannot attribute.

## Send side

Discord playback is **48 kHz stereo Opus**. A TTS model emitting 24 kHz must be resampled once
before encoding — ship 24 kHz and it pitches. Songbird bundles `rubato`; use it rather than
adding a second resampler.

## System dependency

`libopus` is required by every stack above. On Debian/Ubuntu install **`libopus-dev`** (headers
plus `pkg-config` entry), not just the runtime package — a missing `opus.pc` makes the Rust
`opus2` crate fall back to building opus from source, which then fails without
`autoconf`/`automake`/`libtool`/`m4`. Verify with `pkg-config --modversion opus`.

## Verifying receive when nobody is in the channel

There is no honest "it heard me" check without a speaker. Two substitutes:

1. **ASR round-trip on your own TTS output** — synthesise a known sentence, play it through the
   path being tested, transcribe the result, assert the words. Catches silent failure, wrong
   channel layout and resample errors.
2. **Two synthetic speakers with distinct sentences**, asserting per-speaker attribution as
   well as content. A single-speaker test passes even when SSRC mapping is broken.

Neither proves live gateway decrypt under real network conditions. Say so; a passing synthetic
gate is not 24/7 reliability.
