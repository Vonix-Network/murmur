# Video candidate gates

Use for owner-supplied or model-generated intro/background video candidates. This is a reusable acceptance procedure, not a deployment procedure.

## 1. Preserve and identify the source

- Copy the original into an evidence/attachment location without editing it.
- Compute the raw SHA-256 of the copied file and retain the original filename, size, and path.
- Work only in an isolated candidate checkout. Do not replace beta or a deployed release while evaluating media.
- Treat the original as immutable evidence; audio removal, transcoding, cropping, poster extraction, and looping belong only to derivatives.

## 2. Prove the requested modality

Before asking a CLI/model route to generate video:

```sh
agy --help
agy models
agy -p "$PROMPT" --model "$MODEL" --output-format text --print-timeout 8m
```

Use the live CLI help as the syntax authority. Do not assume a file-prompt option exists; if the installed CLI exposes inline prompting through `-p`, use that form. A successful text/image response, model catalog entry, or zero exit code does not prove video/Veo support. Accept video generation only when a real requested video file is produced, located, and independently inspected. Otherwise record the modality as unproven/unavailable for that route and provide a web/Veo prompt or another explicitly authorized path rather than fabricating an artifact.

## 3. Inspect source and derivatives

At minimum, inspect every source and public derivative with `ffprobe`:

```sh
ffprobe -v error -show_entries format=duration,size,format_name \
  -show_entries stream=index,codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames \
  -of json INPUT
```

Check the declared properties against observed values: duration, dimensions, frame rate, video codec, number of video streams, audio presence, and container. Reject or revise a derivative when it silently retains audio, has an unexpected stream, is truncated, or does not meet the candidate's declared display constraints.

A typical silent MP4 derivative is explicit about the selected video stream and audio removal:

```sh
ffmpeg -y -i SOURCE.mp4 -map 0:v:0 -an -c:v libx264 -pix_fmt yuv420p \
  -movflags +faststart DERIVATIVE.mp4
```

Create a fallback only when required by the application, and inspect it too:

```sh
ffmpeg -y -i SOURCE.mp4 -map 0:v:0 -an -c:v libvpx-vp9 -deadline good -crf 32 -b:v 0 \
  DERIVATIVE.webm
ffmpeg -y -ss 00:00:01 -i DERIVATIVE.mp4 -frames:v 1 -vf "scale=1280:-1" POSTER.png
```

Use values appropriate to the project; these commands are patterns, not permission to mutate production. Hash every derivative after it is finalized and bind those hashes into the candidate manifest/pin.

## Audio-bearing arrival candidates and autoplay closure

When the owner requests sound, first inspect the preserved source for an actual audio stream; do not infer sound from the visual file or add a substitute track without explicit approval. Produce audio-bearing derivatives in the isolated candidate tree and verify the intended codecs, sample rate, channel count/layout, duration, and hashes for every container. Keep the original attachment byte-identical and separately hashed.

Audible autoplay is not a reliable initial-state contract. The arrival video should start with `muted`, `defaultMuted`, `autoplay`, and `playsinline`, plus a visible accessible sound control. The control must be wired through the application's actual ref/binding system, not only selected by a data attribute. On click, tap, Enter, or the supported gamepad action, perform `video.muted = false` and call `video.play()` synchronously inside that user-gesture handler; do not defer the play call to a later render/effect/timer, or browser autoplay policy may reject it.

Test both failure branches. If audible `play()` rejects, restore muted state and retry muted playback so the arrival screen remains usable; leave the explicit sound path available for a later gesture when appropriate. If total playback fails, hide the sound control and use the existing poster/canvas fallback. UI state must agree with the actual media state (`aria-pressed`, label, `muted`, `paused`, and fallback visibility), not merely with an attempted state update.

The focused browser matrix should prove initial muted playback, successful gesture-gated unmute, mute reversal, audible-rejection muted retry, total-failure fallback, Skip, the exact application hold, reduced-motion pause/suppression, mobile behavior, and zero unexpected network requests. A source-level presence check for `play()` or an existing audio bus is not proof that the user gesture reaches the video element.

## 4. Separate media duration from application duration

If the application must hold the arrival/loading screen for at least `N` seconds and the source is shorter than `N`, the application must declare looping explicitly (`loop` or equivalent) and keep the arrival timer independent of media duration. Do not mislabel an 8-second file as a 15-second video. Verify that the browser remains on the arrival screen for the full hold, the media is still playing or has looped, and Skip exits immediately through the supported input paths.

For reduced motion, verify that the short arrival path is used and video motion is paused or suppressed. A progress indicator must not imply an animated 15-second journey when reduced motion disables animation.

## 5. Candidate acceptance evidence

The evidence packet should include:

- original-source path and raw hash;
- source and derivative `ffprobe` metadata;
- derivative hashes and exact changed paths;
- application tests/build/smoke results;
- focused browser evidence for duration, loop behavior, Skip, and reduced motion;
- exact candidate commit and canonical pin digest;
- backup/integrity evidence for any replaced prior asset;
- independent read-only verifier result when the change is material;
- explicit `NOT_PERFORMED` effect state unless separately authorized.

Never accept from a worker message, process exit code, visual assumption, source presence, or an unverified media file alone. If a verifier is interrupted or returns no structured verdict, preserve the transcript as a blocker and fail closed; do not convert parent-owned checks into independent proof.
