# Recovering vs authoring guide content from "the old information"

Use when the owner asks for staff guides "curated from the old information" — inherited docs, a migrated wiki, an archived knowledge base, or a previous agent's output. The request assumes the content exists. Verify that assumption before promising a guide set.

## The decision rule

Sweep first, then classify every requested guide into exactly one bucket and say which:

- **Inside the source material** — the procedure exists and can be curated.
- **Traces only** — a reference, runbook, or skill documents that a guide existed, its structure, or the session it came from, but not the guide text. This is a pointer, not content.
- **Absent** — nothing in the corpus covers it; it must be authored from current source.

Report the buckets before writing anything. "The old information contains guides 2, 3, and 5; guides 1 and 4 do not exist anywhere in it and must be authored" is the honest and useful answer. Silently authoring all five and presenting them as curated is the failure.

## Why the sweep is not optional

A corpus can be enormous and still be empty on the subject asked about. Volume is not coverage, and depth in an adjacent subject reads like depth in the requested one until you actually look.

**Worked example — the Isle of Berk case.** The request was an admin guide for restoring dragons. The corpus was: a 303-article migrated knowledge tree, a 2,775-article support wiki, the imported skill library, several local mod source trees, and the Hermes session database. Result:

- **No dragon restore/respawn procedure existed anywhere.** Nothing in the corpus covered it.
- The support wiki's IoB pages are **jar-extract catalogues** — items, recipes, entity ids, variants — generated for a support bot answering "what is this item / where do I find it." They list the 13 dragon entity ids (e.g. `night_fury`, `deadly_nadder`, `skrill`) and nothing about recovering one.
- The genuine runbook material was elsewhere and adjacent, not named for the request: the weekly prune operations doc (panel API quirks, rollback ordering, failure classification, emergency recover script) and the VonixGuardian command surface readable from current source.

The lesson generalises past this pack: **staff-procedure content and in-game-answer content live in different corpora.** A support wiki sized for player questions will not contain what a moderator does when a player loses something.

## Source sweep order

Run these in order; each is cheap and each narrows the next.

1. **Migrated knowledge tree** — the drain of the previous agent's curated notes. Broadest and most likely to hold operator procedure.
2. **Support/wiki corpus** — expect item/recipe/entity catalogues. Check the non-catalogue directories (packs, guides, prose articles) separately from the per-item pages; a large per-item tree can bury the few prose articles that matter.
3. **Imported skill library** — search for the guide class and topic. Expect *structure* and *session origin* here, not content.
4. **Local source trees** — for a mod or service procedure, the authoritative command surface is the command-registration source, not any doc. Read the command literals.
5. **Session history** — last resort, and weakest. A migrated session database may hold the conversation and still not hold the artifact.

### Reading the command surface from source

When a guide needs to name real commands, extract the registered literals rather than trusting prose docs, and extract them from the **cell that matches the live pack**, not the newest one:

```bash
grep -oE '(literal|argument)\("[a-zA-Z_]+"' <cell>/GuardianCommands.java | sed 's/.*("//' | sort -u
```

Cross-cell drift is real: a multi-loader, multi-version project can expose a different subcommand set per cell, and the newest cell is not necessarily the one the live pack runs. Pin the cell to the deployed loader/version before quoting commands.

## Verification gate before writing an operator command

Knowing a command exists in source is **not** enough to publish it. For any procedure that names an in-game action against live data, confirm the backing data actually exists on the live server first — for example, whether the entity ledger tracks the entities the guide will operate on.

Publishing a command that exists but returns "no results" on the live server hands staff a procedure that fails on first use, and they will trust it because it came from you. If the check cannot be run, say the guide is drafted against source and unverified against live data, and mark it as such in the footer.

### Capability is not applicability

The sharper failure: a tool has a plausible-looking command, so the guide is written around it — **without asking whether that tool is how the thing is actually done.**

Worked example, same pack. An entity/block rollback mod exposes `restore` and `rollback` and an entity ledger, so the dragon-recovery guide was authored around them. The owner corrected it: that mod does **not** handle dragon recovery at all. Recovery is **give-commands plus item NBT** — the hard part is restoring the dragon's *variant* and stats, not obtaining a dragon. The mod's ledger records block and entity *changes*; it has no concept of a player's owned pet, its variant, or its attributes. The command existed. It was never the answer.

The rule: **an existing command in a tool that touches the same nouns is not evidence that this is the tool for the job.** Before writing any recovery or repair procedure, ask how the operation is actually performed — and treat "this looks like the tool" as an assumption to be tested, not a finding.

Prompts that surface it cheaply:

- Which subsystem owns this data? (An audit log owns *changes*, not *ownership*.)
- Is there an item/inventory record of this thing existing anywhere, or is state held only on the live entity?
- Does the same-authority tool that manages the surrounding system have a documented path for this specific object?

A quick check that would have caught it: search the item registry for the object's spawn/give items. Finding `*_egg` give-items alongside a `VariantName` NBT key is direct evidence of the real recovery path.

### Recover the mechanism, not just the surface

When the real path is give-commands plus NBT, the guide is only useful if it captures:

- **the exact item ids**, taken from the registry, not inferred from entity names — these diverge (`deadly_nadder` entity → `nadder_egg` item);
- **the NBT key and its type** (`VariantName`, a string) and whether it lives on the item, the entity, or both;
- **the failure signature of a wrong value** — a wrong variant string still spawns a working object with the *default* appearance, which looks like the restore failed when it actually succeeded with bad input;
- **what is genuinely unrecoverable**, stated plainly. Per-object earned progression that lived only on the destroyed entity is gone; do not invent a replacement value for it, and tell the reader to escalate rather than guess.

The pattern to preserve: **the easy half is obtaining the object; the hard half is reproducing its identity.** Write the guide around the hard half — the retrieval of the variant/identity evidence, the verification step with the affected player present, and the honest list of what cannot come back.

## Pitfalls

- Treating corpus size as coverage. A 2,775-article wiki answered none of the requested subject.
- **Writing a repair procedure around a command that exists in a tool that merely touches the same nouns.** Verify how the operation is actually performed before drafting; an audit/rollback system does not own object ownership, variants, or attributes.
- Presenting a jar-extract catalogue as procedural documentation. It enumerates content; it does not describe operations against it.
- Reading content out of a skill reference that documents a guide's structure. Structure surviving is not the guide surviving.
- Quoting commands from the newest source cell when the live pack runs an older one.
- Reporting every requested guide as recoverable, then discovering mid-task that the procedure must be written from scratch. Sweep and classify first; the bucket report is one step, not an interruption.
