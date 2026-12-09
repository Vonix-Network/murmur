# Delivering a long advisory through a small display channel

An advisory worker can return a document far beyond what the owner-facing channel
accepts. The document is usually still worth keeping; it just must not be dumped.

## Step 0 — check the artifact before building anything

Confirm the completion envelope and measure the payload before deciding how to
deliver it:

```python
import json, hashlib
d = json.load(open('/tmp/<wave>/out.json'))
t = d['text']
print(d.get('stopReason'), len(t), len(t.split()))
print(hashlib.sha256(t.encode()).hexdigest())
```

- `stopReason: end_turn` with a large `text` is a real completion.
- A short `text` with `stopReason: cancelled` is the permission-mode defect, not a
  short answer — re-dispatch, do not deliver.
- Record the digest; that is the candidate identity for anything downstream.

## Step 1 — offer explicit delivery choices, do not pick silently

The owner decides how an artifact of this size reaches them. Present the concrete
options and let them choose:

1. **Full text across multiple messages** — only if they ask for it, and only if
   a compression pass has already run (see step 2).
2. **Section-by-section**, starting with the section the owner actually named in
   the request. This is usually what they want: the ask was specific.
3. **File attachment** — the whole document, their own editor, no loss.
4. **Dense in-channel brief + file attached** — decisions, numbers, and
   trade-offs only, with the full document as the backing artifact.

Always state the artifact's exact path. When the path is on disposable scratch
storage, say so and offer to move it somewhere durable before cleanup.

## Step 2 — compress on a worker route, not in the owner-facing context

A full-text delivery of a very long document must not be produced by loading the
whole thing into the orchestrator's context. Dispatch the compression instead:

- Write a bounded brief to a file that names the exact source artifact, the exact
  target path, and the exact byte/word budget per message.
- Dispatch it on the same authenticated CLI worker route used for the original
  generation, with output to a file — never as a paste into the chat turn.
- Require the output to land as files (for example
  `part-01.md`, `part-02.md`, ...) plus a manifest listing each part's path, byte
  count, and sha256, in order.
- Verify the manifest against the files on disk, then report part sizes to the
  owner before sending any of them.

The orchestrator's job is to verify and route the parts, not to hold the text.

## Step 3 — report honestly

The delivery report states: artifact path, digest, measured size, envelope
`stopReason`, and that the content is an advisory candidate. An advisory is never
acceptance, verification, or effect authority, and it authorizes no effect.
