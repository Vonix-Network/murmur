# Verified AGY command grammar

Re-run discovery on the active install because model availability and wrapper behavior can change. In the examples below, set `MODEL` to the exact authorized selector returned by `agy models`.

## Discovery

```bash
agy --help
agy models
```

Expected evidence: help exits 0; `agy models` prints the current catalog. Do not invent a selector that is absent from the live catalog.

## Bounded text route probe

Use one prompt-mode flag. `-p` and `--prompt` are aliases. Do **not** combine either one with `--print`.

```bash
agy -p 'Return exactly AGY_ROUTE_OK and nothing else.' \
  --model "$MODEL" \
  --output-format text \
  --print-timeout 90s \
  --disable-slash-commands
```

Equivalent long form:

```bash
agy --prompt 'Return exactly AGY_ROUTE_OK and nothing else.' \
  --model "$MODEL" \
  --output-format text \
  --print-timeout 90s \
  --disable-slash-commands
```

Expected evidence: exit code 0 and the exact sentinel. A timeout, partial answer, or different text is an unproven route.

## Sandboxed source edits without Bash

In a disposable directory, use `write_file` to create `probe.txt` containing `width=100` and a trailing newline. Run `terminal` in that directory with the exact selector found in `agy models`:

```bash
agy --model "$MODEL" --mode accept-edits --sandbox --print-timeout 50s \
  -p 'Use native file editing tools to change probe.txt from width=100 to width=250. Only this file; no shell commands or external tools.'
```

Use `read_file` to require `width=250` before dispatching source work. Keep `--mode accept-edits --sandbox` for the source-only run, use one prompt flag, and save the brief outside the isolated candidate. For example, run this with `terminal(workdir=<candidate directory>)` and an outer timeout longer than `--print-timeout`:

```bash
agy --model "$MODEL" --mode accept-edits --sandbox \
  --log-file "$LOG" --print-timeout "$LIMIT" -p "$(<"$BRIEF")" > "$RESULT" 2>&1
```

Put the native-tool constraint and the first file to read at the top of the brief. Prohibit Bash even for discovery, and name the exact paths and gates Oro owns. Inspect the returned diff and AGY's model-resolution log locally. If Hydrogen supplies a deletion patch, require `git apply --numstat "$PATCH"` to name only the intended deletion and `git apply --check "$PATCH"` to succeed before applying it as part of integration.

## Candidate task with reference directories

`--add-dir` is repeatable and was verified for the logo workflow. Pin the output path in the prompt and require a real artifact.

```bash
mkdir -p /root/agy-candidate-output
agy -p 'Create the requested asset. Save the actual PNG as /root/agy-candidate-output/candidate.png. After it exists, report the path. Do not return only a prompt.' \
  --model gemini-3.7-flash-high \
  --output-format text \
  --print-timeout 8m \
  --disable-slash-commands \
  --add-dir /root/agy-candidate-output
```

For a visual reference, add another directory:

```bash
--add-dir /absolute/path/to/reference-directory
```

Do not pass secrets in prompts or reference directories.

## Artifact read-back

A prose claim is not artifact evidence. Verify the pinned file independently:

```bash
file /root/agy-candidate-output/candidate.png
stat -c '%n | %s bytes | %y' /root/agy-candidate-output/candidate.png
python3 -c 'from PIL import Image; import sys; im=Image.open(sys.argv[1]); print("format=", im.format, "size=", im.size, "mode=", im.mode)' /root/agy-candidate-output/candidate.png
```

Expected evidence: a real image type, non-zero size, expected dimensions, and a visual inspection with `vision_analyze`.

## Read-only vision review of existing images

Asking AGY to *look at* an image is a tool-gated operation, not a plain text
prompt: in headless `-p` mode the file-read tool is approval-gated and returns an
empty result without a human to approve it. The symptom is a silent empty answer,
not an error, so it is easy to misread as "vision does not work".

```bash
cd /absolute/path/to/image-directory
agy -p 'Look at the image sec-00.png in the current directory. Describe only what you see: layout structure, typography weight, whether corners are square or rounded. Be concrete about geometry. Do not guess hex colors.' \
  --model gemini-3.8-flash-high \
  --output-format text \
  --print-timeout 180s \
  --disable-slash-commands \
  --dangerously-skip-permissions
```

Two things make this reliable:

- **`cd` into the image directory** and refer to the file by bare name. A path in
the prompt without `--add-dir` for that directory leaves the tool unable to reach
the file.
- **`--dangerously-skip-permissions` is required for the read tool.** Scope it to a
directory containing only non-sensitive reference images, keep the task read-only,
and never point it at a directory holding credentials, keys, or customer data. The
flag is what unblocks the tool; the containment is what keeps it safe.

Timeout budgeting: one image with a focused prompt fits in ~180s at the `high`
selector. **Four images in one prompt timed out at 4 minutes with the turn still in
progress.** Review images one at a time, or at most two, and keep each prompt under
~200 words with an explicit "max N words" cap.

## Treat vision output as a hypothesis list, not a defect list

A vision model reviewing a rendered page reports real defects and confident
falsehoods in the same breath. Verify every claim against computed geometry before
acting, and record which claims were refuted — the refutation is the evidence that
the review was actually adjudicated.

Claims that were measurably false in practice, all of which a reviewer asserted
with confidence: glyphs colliding across headline lines (line tops were 88px apart
against a ~78px cap height), an unaligned eyebrow marker (dot and text centres
differed by 2px), a divider that "stops in mid-air" (it terminated exactly on the
content shell edge), and body text failing contrast (lowest measured pair was
5.82:1 against a 4.5 requirement).

So: run the measurement, then decide. Accept the defect only when a number or a
screenshot region confirms it. Conversely, do not dismiss the whole review — the
same pass that invented collisions also correctly caught a duplicate label, a
21px inline link under the 24px target minimum, and a real dead quadrant.

## Flags observed in `agy --help`

`--model`, `--prompt`/`-p`, `--print`, `--print-timeout`, `--output-format`, `--add-dir`, `--disable-slash-commands`, `--sandbox`, `--mode`, `--agent`, `--conversation`, `--continue`, and `--new-project` are listed by the current CLI. Only use flags whose behavior is needed and re-check the live help before relying on an untested combination.

`--dangerously-skip-permissions` exists but is not part of the safe canonical path. Use it only for an owner-authorized, isolated effect; never use it to bypass an unclear route, data-class boundary, or production control.
