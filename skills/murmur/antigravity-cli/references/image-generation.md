# Resumable image batch via `agy`

Pattern for rendering a large, fixed asset set (card art, icons, sprites) with
the Antigravity CLI when the work exceeds a single quota window.

## Why a driver script rather than a shell loop

- **Idempotence.** Skip any target whose asset already exists and validates, so
  a re-run after a quota reset continues instead of restarting.
- **Verification.** `agy` reports success in prose regardless of outcome. The
  driver, not the model, decides whether an asset is real.
- **Durability.** Persist a per-item JSON report after every result so progress
  survives a crash or a kill.
- **Concurrency.** `agy` invocations are independent; fan out with a thread pool
  (4 workers is a sound default).

## Validation is the core of the driver

Do not trust existence alone. Check, in order:

1. file exists
2. size above a floor (a few KB) — catches empty writes
3. magic bytes identify a real image (`\x89PNG`, `\xff\xd8\xff`, `RIFF`, `GIF8`)
4. dimensions parse and clear a minimum (reject tiny/failed renders)

Return `(ok, detail)` from one shared `probe()` used by the skip check, the
post-render check, and the final tally, so all three agree.

## Resuming across quota windows without a running process

A single long batch cannot outlast a quota reset, and a process cannot be kept
parked for hours waiting for one. Progress is already durable — the skip logic
plus the per-item report — so the resumable unit is a **recurring scheduled
sweep**, not one long run: a job that renders whatever the current window allows,
reports the real before/after count, and exits cleanly on `429`. Give the sweep
the same job for each window and it converges without supervision.

Do not let the absence of a live process read as "stalled": the work is complete
for that window. The scheduled sweep is the mechanism that resumes it.

## Format drift

A prompt requesting `.png` often yields JPEG bytes at that path. Detect the real
format from magic bytes. If the asset set needs one uniform format, transcode
after generation rather than assuming the model honored the extension.

**A set member whose dimensions differ from its siblings is a foreign image.**
Every asset from one generation run shares the same dimensions, so an outlier did
not come from that run. Inspect it — it may be a third-party image (often from an
unrelated generator, carrying its own watermark or attribution) that landed in
the directory. Crop the corners and scan for bright watermark text across the
whole set before publishing, and treat a hit as a defect to re-render. Do the
same check for an image that is dramatically smaller or larger in bytes than its
siblings.

**Check for duplicate stems before reporting a count.** A retry or a second run
can leave BOTH `<stem>.png` and `<stem>.jpg` for the same asset. Counting
`ls | wc -l` then over-reports and the set stops being one-to-one with the
source list. Resolve a stem to a single preferred file (`.png` first), delete
the redundant variant, and validate the crosswalk — one file per source ID —
directly rather than trusting a directory count.

## Interrupted and stale runs

- Killing a batch is a normal control action, not a failure. Expect a SIGTERM
  (`exit code 143`) notification for the killed process; do not treat it as a
  new defect or restart the work because of it.
- A background job's completion notification can arrive **after** you have
  already superseded its output. Before reacting to any late notification,
  compare it against current on-disk state; if the work was already redone,
  the notification is stale and needs no action.
- Never let two batch processes write the same output directory at once — a
  slow pilot plus a fresh parallel run will race on the same filenames. Wait
  for the earlier process to exit, or scope each run to disjoint IDs.

## Quota exhaustion

Image generation is metered separately from text/model calls. Symptoms:

- the first N items succeed, then every subsequent one fails
- the failure text contains `429 RESOURCE_EXHAUSTED`
- the message names a reset window (often hours)

When this happens: stop the batch, keep the assets already on disk, keep the
report, and let the **scheduled sweep** (above) pick it up in the next window.
The skip logic makes the restart cheap and safe. Do not loop retrying in one
process — it burns the window without producing assets.

A quota probe must target an item that is genuinely **not yet rendered**.
Probing with an already-complete item returns `skip`, which says nothing about
the quota and will read as "quota fine" when it is still exhausted. Select an
unrendered ID, or the probe is worthless.

## Retry structure

Wrap the thread-pool pass in `retries + 1` passes, collecting only the failures
from the previous pass as the next pass's `todo`. This absorbs transient errors
without re-rendering successes.

## Command shape per item

```
agy -p '<absolute-path instruction + positive prompt + negative prompt
        + aspect ratio + "do not ask for confirmation">' \
    --model gemini-3.1-pro-high \
    --dangerously-skip-permissions \
    --print-timeout 300s
```

The explicit absolute output path is mandatory; without it the model may only
describe the image. See the parent skill's Image generation section for the
full prompt template.

## Reporting

At the end, print both the per-status counts (`ok` / `skip` / `fail` /
`timeout`) and the independently re-scanned count of valid assets on disk. The
two must reconcile; a divergence means `probe()` and the tally disagree and the
validation is not trustworthy.
