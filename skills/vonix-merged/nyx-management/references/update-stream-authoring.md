# Authoring the update stream: community-safe pages the bot can answer from

A knowledge base answers "what is X". It does not answer "what changed", "did this get
fixed", "when did that happen" unless shipped work is written up as its own content. The
update stream is that layer: one short page per completed change, written for the people
who use the service — not for the operator who shipped it.

## Write it when the work is FINISHED, not when it is planned

One page per shipped change. Never rewrite an older article to cover a newer change — post
a new one. The dated list is the whole value: it answers "what changed lately" and "is this
new" without anyone re-deriving it from logs or from whoever was in the session.

## The page type must be registered, or it is off-taxonomy

Adding a directory is not enough. Register the new type in the schema's page-type list, add
its tag to the taxonomy, document the directory in the layout block, and state the authoring
rules there. An unregistered type will not be linked or maintained consistently, and the
next session has no instruction that the section even exists.

Name pages `YYYY-MM-DD-<area>-<topic>` where `area` is open (pack, network, support, panel,
website). Tying the filename to one pack makes a general stream look pack-specific and
discourages non-pack entries.

## Safety is enforced, not advisory

These pages are quoted to the public. Run a scan in the publisher and **refuse to publish**
on a hit, rather than reviewing afterwards. Block at least:

- internal paths (`/opt/`, `/root/`, `/var/`), database and table names
- file hashes, exact byte counts, check-suite and tool output
- service, panel and internal-tool names; staging and snapshot directory names
- staff procedures and internal workflow
- **player names harvested from logs** — the easiest thing to leak by accident

## Content rules

- **Answer first.** The opening paragraph carries the fact; retrieval returns only a leading
  slice of the page, so a buried answer is an absent answer.
- **Answer the three questions**: what changed, is my stuff safe, do I need to do anything.
- **State what did NOT change** when something is at stake (progress, saves, configs,
  inventories). That reassurance is content, not filler.
- **Never claim a fix you did not verify.** Say what to watch for instead of asserting.
- End with one recovery path: where to report a problem, and what to include.

## Surface it where questions actually land

A short new article cannot outrank a long established page on a generic query, because
ranking is term-frequency based with no rarity weighting. Putting the article in the corpus
is necessary but not sufficient.

Also write the current state **into the main page for that area** — a short "Latest update"
block near the top linking the dated article. That page is what generic questions hit, so it
carries the answer; the article holds the detail. Update the main-page block in the same pass
or it silently becomes the stale claim it was meant to replace.

## Reach for automation last

A scheduled generator for this is usually over-engineering. The durable mechanism is that
every completed change gets a page at the time it ships, authored by whoever shipped it,
through a publisher that enforces the safety scan. Automate only when the volume of changes
makes manual authoring the actual bottleneck.
