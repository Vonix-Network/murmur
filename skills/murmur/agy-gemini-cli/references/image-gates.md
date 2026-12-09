# Image and asset evidence gate

## Required evidence split

Keep these facts separate:

1. **Catalog:** the selector appears in `agy models`.
2. **Text route:** a bounded exact-selector probe returns complete output.
3. **Asset route:** the actual AGY task accepts an image/asset request.
4. **Artifact:** the requested file exists and is readable.
5. **Visual quality:** visual inspection confirms the result matches the pinned brief.

A catalog entry or successful text response does not prove image generation. A CLI success message does not prove a file exists.

## Asset procedure

1. Pin the exact selector, prompt, reference directory, output path, dimensions, and forbidden content.
2. Run the command from `references/commands.md` with `--add-dir` for references and output.
3. Require the prompt to create the actual artifact, not merely return a generation prompt.
4. Read back file type, byte size, dimensions, and mode.
5. Run `vision_analyze` against the exact file.
6. Keep the output in a candidate directory until separate publication or deployment authority exists.

## Brand/logo minimums

For a brand mark, request no watermark, no accidental text, no notification badge unless explicitly requested, and a clean silhouette. Generate a detailed master and a simplified small-size variant when the asset will be used as an icon.

## Failure handling

- Missing file: asset route failed; do not report success.
- Wrong type or dimensions: candidate failed the artifact gate.
- Visual mismatch or unintended text: candidate failed visual acceptance; revise the prompt or create a successor candidate.
- Provider/auth/permission error: preserve the error class and stop; do not silently switch routes.
