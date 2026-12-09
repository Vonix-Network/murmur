# Community image pipeline (submit → review → publish)

For a wiki whose screenshots come from players. Two invariants drive the whole
shape: **nothing publishes without approval**, and **only real captures exist**
(no AI-generated, rendered or placeholder art, ever — an empty slider is the
correct state when no real shot exists).

## Directory shape

The queue lives **outside the content tree**, so a build that walks `content/`
cannot see an unreviewed file even by accident.

```
.submissions/pending/<id>/
    submission.json      record: slug, sha256, caption, credit, attestation, ip_hash
    source.png           payload, validated by magic bytes
.submissions/rejected/<id>/        moved here, never referenced by any manifest
content/images/<slug>/
    manifest.json        only approved entries: approved:true
    <id>.png             bytes copied here at approve time
```

`manifest.json` is the single gate the build reads. A file present in the
folder with no approved manifest entry is invisible — that is the point.

## Record layout: make the reader agree with the writer

The failure that costs an hour: the writer stores one directory per id holding
`submission.json`, the reader globs the top level for `*.json`, finds nothing,
and reports "queue empty" right after a successful POST. `queue empty` is
indistinguishable from "no submissions arrived", so you go debugging uploads.

```js
// WRONG — a flat scan of a per-id-directory queue is always empty
readdir(PENDING).filter(f => f.endsWith(".json"))

// RIGHT — read inside each id dir, and tolerate a legacy flat record
for (const e of await readdir(PENDING, { withFileTypes: true })) {
  if (e.isDirectory()) {
    const rec = join(PENDING, e.name, "submission.json");
    if (!existsSync(rec)) continue;
    out.push(JSON.parse(await readFile(rec, "utf8")));
  } else if (e.name.endsWith(".json")) {
    out.push(JSON.parse(await readFile(join(PENDING, e.name), "utf8")));
  }
}
```

**Test the reader with a record the writer produced** — POST through the real
endpoint, then list. A fixture hand-written to match the reader proves nothing
about the writer.

## Upload validation

Validate the **magic bytes**, never the extension or the declared Content-Type:

```js
png  89 50 4E 47
jpg  FF D8 FF
webp "RIFF" at 0 and "WEBP" at 8
```

Also: cap size on the stream (not just the declared `content-length`), require
the target page to exist in the build, and store the client IP as a salted hash
only — enough for an abuse trail, not an identity.

## Approval is where the policy lives

`approve` must refuse, not warn, when:

- the submitter's `attestation_real` is not `true` ("this is a real in-game
  capture") — an unattested image is not approvable by anyone;
- no caption is supplied — the curator writes the final caption, the submitted
  one is only a suggestion, so the form must tell the submitter that;
- no credit is supplied — an image with no attribution does not ship.

Then, and only then, copy the bytes into `content/images/<slug>/`, write the
manifest entry with `approved:true, approved_by, approved_at, sha256`, and move
the id dir out of `pending/` (rename to a `.approved-<id>` marker under
`rejected/`, or a `processed/` dir) so the queue is not stuck.

## The build is the third gate

Even a staff-added manifest entry passes through the build check. Refuse to
render any approved entry whose declared origin looks synthetic, and **report it
as a build problem** rather than dropping it silently:

```js
const origin = String(entry.origin || "").toLowerCase();
if (origin.includes("ai") || origin.includes("synthetic") || origin === "generated") {
  problems.push(`${slug}#images[${i}]: origin "${entry.origin}" not permitted`);
  continue;                       // never reaches dist/media/
}
if (!entry.caption?.trim() || !entry.credit?.trim()) {
  problems.push(`${slug}#images[${i}]: approved image needs a caption and credit`);
  continue;
}
```

Copy media into `dist/media/<slug>/` **only** for entries that survived that
loop. A rejected or unapproved file must not exist in the output tree at all.

## Form copy that does real work

State the rule plainly on the form, and state the consequences, not just the
policy:

> Submit a screenshot or photo you took in game. AI-generated images, renders,
> mockups and edited composites are **not accepted** — they are rejected on
> review and never appear on a page.

And set expectations about editing: the caption may be rewritten by the curator.
A submitter who expected their wording to survive will otherwise read the
rewrite as an error.

## Test the whole lifecycle, then remove the fixtures

Exercise all four paths and assert the negative ones:

1. submit without attestation → refused with a specific message;
2. submit + attest, `list` shows it (this is the test that catches the reader
   bug);
3. `approve` without caption → refused; with caption → slider appears on the
   page and the media URL returns 200;
4. submit → `reject` → the string appears **nowhere** in `dist/` and no manifest
   exists for that slug;
5. inject a manifest entry with `origin: "AI-generated"` → build emits a
   problem and the file is absent from `dist/media/`.

**Delete your test images before shipping.** A generated gradient test pattern
sitting in `dist/` violates the same rule the pipeline enforces; broad build
with zero images and no slider is the honest state.

## Known gaps to state, not hide

Per-IP rate limiting, notification on submission, and any dashboard approval
surface are usually absent in a first cut. Say so explicitly in the status
record and gate public exposure on adding rate limiting.
