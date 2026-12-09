#!/usr/bin/env python3
"""Triage a distorted-stream audio complaint into a mechanism.

A subjective "it screamed at me in distortion" has several very different causes, and
guessing costs a rewrite. Run this before touching a resampler or an audio format.

Usage:
    python3 audio_distortion_triage.py produced.wav
    python3 audio_distortion_triage.py --mix 30 clean-48k.wav   # simulate N concurrent chunks

Metrics printed per signal:
  peak     near full scale (32767) means clipping or full-scale noise
  rms      healthy speech sits around -18 to -22 dBFS
  zcr      zero-crossing rate; speech at 24 kHz is roughly 0.05-0.20. Near 0.5 is white
           noise, the signature of WRONG ENDIANNESS or audio read as garbage
  clipped  samples at or beyond +-32000

--mix N sums the file into N overlapping segments and reports the result, which tests
"many tracks played at once" without a live call. A ~12 dB RMS jump over the clean
signal IS that signature.
"""
import argparse
import math
import struct
import sys
import wave


def read_wav(path: str):
    w = wave.open(path, "rb")
    if w.getsampwidth() != 2:
        raise SystemExit(f"expected 16-bit PCM, got {8 * w.getsampwidth()}-bit")
    n = w.getnframes()
    channels = w.getnchannels()
    frames = struct.unpack(f"<{n * channels}h", w.readframes(n))
    rate = w.getframerate()
    w.close()
    if channels > 1:
        # Downmix: the metrics are only meaningful on one signal.
        frames = tuple(
            sum(frames[i : i + channels]) // channels
            for i in range(0, len(frames), channels)
        )
    return list(frames), rate


def describe(name: str, samples: list) -> None:
    n = len(samples)
    if n == 0:
        print(f"{name}: EMPTY")
        return
    peak = max(abs(v) for v in samples)
    rms = (sum(v * v for v in samples) / n) ** 0.5
    crossings = sum(1 for a, b in zip(samples, samples[1:]) if (a < 0) != (b < 0))
    zcr = crossings / max(1, n - 1)
    clipped = sum(1 for v in samples if abs(v) >= 32000)
    dbfs = 20 * math.log10(rms / 32768.0) if rms > 0 else float("-inf")
    print(
        f"{name}: n={n} peak={peak} rms={rms:.0f} ({dbfs:.1f} dBFS) "
        f"zcr={zcr:.3f} clipped={clipped} ({100.0 * clipped / n:.1f}%)"
    )
    verdicts = []
    if clipped:
        verdicts.append("CLIPPING -> gain or mix pile-up")
    if zcr > 0.40:
        verdicts.append("ZCR HIGH -> wrong endianness or not audio")
    if 0 < peak < 1000:
        verdicts.append("PEAK VERY LOW -> near silence, or scaled twice")
    if verdicts:
        print("    " + "; ".join(verdicts))


def mix(samples: list, chunks: int) -> list:
    """Sum the signal into `chunks` overlapping segments: what N concurrent tracks do."""
    size = max(1, len(samples) // chunks)
    out = [0] * size
    for c in range(chunks):
        seg = samples[c * size : (c + 1) * size]
        for i, v in enumerate(seg):
            out[i] += v
    # softclip, matching songbird's use_softclip
    return [
        int(max(-1.0, min(1.0, math.tanh(max(-1.0, min(1.0, v / 32768.0))))) * 32767)
        for v in out
    ]


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Triage distorted streamed audio into a mechanism."
    )
    ap.add_argument("wav", help="WAV of what the pipeline actually produced")
    ap.add_argument(
        "--mix",
        type=int,
        default=0,
        help="also simulate this many concurrent chunks (tests the mixed-tracks hypothesis)",
    )
    args = ap.parse_args()

    samples, rate = read_wav(args.wav)
    print(f"file: {args.wav} rate={rate} Hz")
    describe("as-produced", samples)
    if args.mix > 1:
        describe(f"if mixed as {args.mix} concurrent chunks", mix(samples, args.mix))
        print(
            "    a jump of ~12 dB RMS over 'as-produced' is the concurrent-tracks signature"
        )
    return 0


sys.exit(main())
