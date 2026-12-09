# Converting a bulk knowledge base into curated wiki pages

When a wiki has to cover an existing corpus (a support bot's KB, a scraped
knowledge store, an old documentation site), the owner will usually say "every
topic becomes a page" and mean *curated* pages. The failure mode that gets
rejected is a raw import: 3,000 machine-mangled articles that read as slop.

## The rule, stated once

**Conversion is not an import.** A staged page is not a wiki page. The tooling
removes drudgery and blocks accidents; a human writes and verifies the prose.

Machine-rewriting thousands of pages is exactly the slop being banned. Paraphrase
at scale is indistinguishable from invention at scale, and nobody will proofread
3,000 pages to find the 40 that were wrong.

## Staging that cannot leak

Write converted pages into a staging directory the build provably cannot read.

- Choose the prefix **and verify the walker's exclusion rule matches it**. A
  convention like "skip dot-directories" does **not** exclude `_staging`; the
  result is an entire uncurated corpus published on the next build.
- Prove it with a guard page: write a staging file marked `status: published`,
  build, and assert the slug's output directory does **not** exist. Assert absence
  of the built artifact, never the presence of the guard in the walker's source.
- Emit `status: draft` **and** a `needs_curation: true` flag in every staged
  page's frontmatter, so a page cannot publish by omission.
- Leave an explicit curator comment in the body: verify against live data, write
  the summary, move the file, flip the status, delete the comment.

## What the converter may and may not do

Allowed (mechanical, safe):

- map the source slug to a wiki slug, category and type;
- extract structured facts it can see (counts, versions, loaders);
- **strip lines that must never be public** — provenance stamps, internal store
  and service names, server-address rows, low-confidence markers;
- report what it staged and what it skipped, with a reason per skip.

Not allowed:

- paraphrasing, summarising, padding, or "improving" the prose;
- inventing a summary — emit `summary: ""` with a comment demanding one;
- publishing. Ever.

The body should be the **source body verbatim minus stripped lines**. That keeps
the curation honest: what the curator reviews is what the source said.

## Classify before converting, and order the exclusions

Most corpora have several slug families (mods, quests, guides, packs, servers,
rules). Map families to category + type explicitly, and handle **exclusions
first**: a family you are told to drop (e.g. server pages) can share a prefix
with a family you must keep (e.g. `servers-rule-NN` policy pages). Matching the
exclusion pattern before the keep pattern silently deletes the good pages — the
plan output is where you catch it, so always run a plan pass and read the counts
before staging anything.

## Verify against ground truth, not against the KB

The KB text is the *backbone*, not the authority. Real sources outrank it:

1. the pack/artifact contents themselves (a `mods/` directory, an archive, a
   scanned panel inventory);
2. the running service's own listing;
3. the KB text, last.

A verifier that compares a page against real contents is far more valuable than
one that re-reads the KB. Two checks earn their keep immediately:

- **Count cross-check.** Page claims "388 jars"; the scanned inventory has 388.
  Two independent sources agreeing is strong evidence and cheap to compute. A
  mismatch (page says 140, inventory has 141) is a real defect the curator must
  fix — report it, never auto-correct the prose.

  **But a mismatch is only fixable when you can establish which source is newer.**
  Check the dating before touching the number: a scan carries a timestamp, while
  prose frequently claims authority (`## jar-verified`) without one. Where the page
  asserts verification and the scan is undated relative to it, you cannot tell
  whether the artifact changed or the page was always wrong — and a difference of
  exactly one is the signature of a single item added or removed between two
  observations, not of an error. Editing the number to match the other source
  asserts an ordering you have no evidence for, which is the same unverified edit
  the pipeline exists to prevent. Leave it open, record both values with their
  dates, and name what resolves it (a fresh listing). "Two sources disagree and I
  cannot date them" is a correct and reportable state.
- **Set difference.** Mods installed but not named on the page; names on the page
  that are not installed. Print a capped list per direction.

Two design rules for that verifier:

- **Map the pack to the inventory's own key explicitly.** The inventory keys on
  the panel's server name, which is not the pack slug. A fuzzy `ilike '%slug%'`
  match will happily "verify" the wrong box and report a false pass.
- **Report `cannot verify` rather than guessing.** If no pack source is reachable,
  say so with the reason and what would unblock it. A silent pass on an
  unverifiable page is worse than an admitted gap.

Never let the verifier edit a page. It prints a curator action list.

## A substance floor, and the short entry that is not slop

Most corpora contain rows that are metadata, not articles: a jar name, a version,
a one-line author blurb. Importing them produces hundreds of pages that say
nothing, which is the same rejection as a raw import arriving by a different door.

**Set a measurable substance floor** (a few hundred characters of body after
stripping) and record every page it rejects with a reason. A converter that
publishes everything it successfully parsed is not applying a standard.

But the floor is not the only destination. Sort the rejected rows into two piles:

- **Enrichable** — real data exists to make a genuine page. A thin mod stub plus
the pack's extracted item inventory (counts by kind, sample registry ids) becomes
a page that answers "what does this add?". Enrich from measured data; never pad
with prose to clear the floor.
- **Genuinely thin** — a library mod that registers no player-facing items. Write
  a short entry here: title, modid, version, loader, author, jar name, size, and
  one honest sentence saying it is infrastructure you will not interact with
  directly. Every field is source data and nothing is inferred, so it is not
  slop — **but it is a holding shape, not a published article** (see below).

Expect to need both tiers in the same batch: one pack had 384 mods, 204
enrichable and 180 genuinely thin.

### A short entry is a draft state, not a publication tier

When the bar is a reference-grade wiki ("would this sit alongside theirs?"), a
short entry **does not clear it**, however honest its fields are. It answers
"what is this in my mod list?" and nothing else — no progression, no mechanics,
no reason a player would choose it. Publishing hundreds of them produces a wiki
that is technically factual and still reads as unfinished.

So the destination for the thin tier is **`status: draft`**, with the short entry
as its content so a curator has something to start from. Not published.

The failure this prevents is specific and it happened: short entries were
published as a stopgap, the owner found them, and the standard that had to be
restored was "thin pages stay drafts". Two separate lessons:

- **A publishing count is not a goal.** Never publish to move a number. The
  honest report is `N published, M drafts awaiting curation, here is why each M
  is not publishable yet` — a bare "2,134 pages live" invites exactly this
  correction.
- **When you discover below-bar pages already published, demote them first and
  argue later.** Restoring the bar is one reversible status flip and takes a
  minute; the content is untouched and any page can be promoted once genuinely
  written. Queue the deep curation behind that, do not let the violation stand
  while a worker runs.
- **Make the demotion a script, and report the split.** Scan published pages for
  body length under the floor, flip `status`, and print the per-directory count.
  Reversible by construction, and it proves the bar is enforced rather than
  asserted.

## Derive identity from the source file, never from a working copy

A correction or re-derivation pass is usually implemented as: copy the source to
a temp path, transform it, write the result to the destination. That shape has
two failure modes that both ship silently:

- **The slug or title falls back to the temp filename.** Any `title or path.stem`
  and `slug or path.stem` default now produces a page titled `_tmp_1234` or a
  route named after the scratch file. Pass the real stem in explicitly, and
  validate that no published slug or title starts with the temp prefix.
- **The source is rewritten in place, so the next pass reads its own output.**
  If the transform strips the very fields the next derivation depends on (a jar
  line, a declared id), the second run silently degrades. Treat KB dumps as
  **immutable**: always re-derive from a fresh dump, and if a pass must correct
  existing pages, have it read the pristine source again rather than the page it
  wrote last time.

A corollary that cost real time: when a fixed derivation is *overridden* by a
value an earlier run wrote back into the source, the outputs are byte-identical
and the fix looks like it did nothing. Precedence has to be explicit — primary
evidence (the artifact filename) wins over any previously-declared field.

## A correction pass that reports success did not necessarily run

After fixing an extraction or derivation bug, **diff the artifact** — do not trust
the exit code, and do not trust the rewrite's own count. Three separate bugs in
one session each reported `N rewritten, 0 skipped` while the file on disk was
unchanged or still wrong, because the pass was reading an already-transformed
input, was skipped by an early-exit branch, or had its correct value overwritten
by a stale field.

The cheap check: read one known file and grep for the value you changed. If the
output is identical before and after a fix, the write never reached that file.

## Delegating the bulk curation to a worker CLI

Bulk curation is delegable — a coding-agent CLI with shell access can review
hundreds of pages against the brief while you continue other work. The rules that
make it safe:

- **The brief must contain the bar, the sources in priority order, the hard
disqualifiers, and an explicit permission to publish nothing.** Say "a page that
cannot meet this stays a draft; that is a correct outcome, not a failure" in those
words. Without it a worker optimises for pages-published and pads to hit a number.
- **State the remote-access shape.** If the content lives on another host, say so
and show the invocation (`ssh host 'python3 - <<"PY" … PY'`). A worker that
assumes local paths spends its run discovering they do not exist.
- **Do not block on it.** Dispatch to the background and do your own items in
parallel. Waiting idle on a worker is the whole cost of delegating with none of
the benefit.
- **A worker's completion is a self-report, not acceptance.** Verify independently
  before you tell the owner anything shipped:
  - open several of the pages it named as examples and confirm they exist and are
    the length it claimed;
  - re-run the floor and template-leak checks yourself rather than reading its
    transcript of them;
  - re-run the full rendered gate suite, because it changed hundreds of files;
  - spot-check that its own tagging landed (a field it was told to set is the
    cheapest signal that it followed the brief at all — one worker reported every
    page curated while leaving the author field untouched).
- **Expect it to surface your own debris.** A worker auditing the tree will find
  artifacts from earlier failed passes (temp-named files, orphaned drafts). Treat
  those as your bug, fix them, and add the gate that would have caught them.
- **Report the split it produced, and why the remainder stayed draft.** "212
  promoted, 648 kept as drafts" with a breakdown by reason is the deliverable; the
  published count alone is not.

### Coverage percentage moves opposite to the bar

Once you measure "how many source rows resolve to a live page", demoting below-bar
pages makes that number **fall**. That is the standard working, not a regression —
the denominator is the source corpus, so removing bad pages necessarily reduces the
ratio. Say this explicitly when reporting a drop, or the owner reads it as lost
ground. The honest framing: `X published at standard, Y drafts awaiting curation,
N source rows with no page` — three numbers, not a percentage alone.

## Reference guides are a research source, not an extraction source

A third-party wiki's coverage of the same mods is genuinely useful — matched
against a thousand pages, a hundred-plus overlaps is a normal hit rate, and their
guides carry progression, controls and gotchas the KB lacks.

But **you cannot machine-distil their prose into your page**:

- Extracting their **section headings** produces a table of contents, which is
  navigation, not knowledge. It looks structured and teaches nothing.
- Extracting their **sentences** produces mangled fragments — leaked step numbers,
  recipe-flow arrows glued to the front of a sentence, truncations mid-clause —
  and the result reads exactly like the machine slop the whole pipeline exists to
  prevent.

The working division: use the reference to learn, then **write the section by
hand** in your own words, keeping only claims you have verified are true of your
version, and attribute it. A person can read two guides and write one paragraph;
a script cannot, and every attempt produces filler.

## Reporting progress so curation is visible

An owner watching a conversion needs the split, per batch, in the thread:

```
staged N | verified M (count-matched) | drift D | cannot verify U (reason)
```

Name packs/pages, not totals alone. "Curated in the background" reads as "not
done"; a table of which pages cross-verified against real contents and which did
not is the evidence that the standard is being held.

## When the owner says "everything at once"

A request for full scope with full curation is **not** permission for a raw bulk
import, and it is not a request for a stub tier. It means the whole corpus gets
re-curated. Say plainly that the volume makes per-page human verification the
long pole, give the honest coverage numbers, and keep staging — never trade the
standard for speed, and never quietly publish the unverified remainder.

## Asking the owner

Before a long conversion, confirm the source of truth when counts disagree
across copies. Two stores holding "the same" corpus at different sizes (and one
missing an entire subtree) is common; picking the smaller one because it is
"live" silently ships a smaller wiki than expected. Report both counts and the
specific missing subtree, and get a ruling.
