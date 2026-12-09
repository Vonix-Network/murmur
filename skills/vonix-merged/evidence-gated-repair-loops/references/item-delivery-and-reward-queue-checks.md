# Item-delivery and reward-queue correctness

Review checklist for code that transfers items into a player inventory and tracks a queue of things owed (claims, returns, rewards, mail). Distilled from a Minecraft economy-mod review in which an independent reviewer rejected a candidate whose test suite was fully green.

## Why this class of defect survives a green suite

Item delivery sits behind an API whose contract is easy to misread, and it mutates a queue whose state is usually only asserted through helpers. Both halves fail silently:

- The suite exercises the queue logic with healthy inputs, so no delivery ever fails.
- Aggregating predicates are asserted over empty collections, so they hold vacuously.
- A helper introduced by a fix is tested directly, while production still calls the old path.

None of these produce a failing test. Treat "tests pass" as no evidence at all for this class until adversarial cases below are in place.

## Delivery-API contract checks

1. **Read the mapped class, not the API’s name.** Decompile the inventory/container type (`javap -p -c` against the loom-mapped or named jar) and confirm which slot collection the insert path actually walks. Container size and insertable size are routinely different.
2. **Confirm the boolean is not the whole answer.** A partial insert that cannot complete returns failure while having already moved items. Check the leftover copy as well as the return value.
3. **Check the return value at every call site.** Grep for the insert call across the module — a second call site added later (bulk path, migration path, admin path) reintroduces the same defect even when the primary path is guarded.
4. **Order: deliver → commit ledger/journal → remove from queue.** Read the statement order. Removing or journaling before delivery converts any refusal into permanent loss, and the record will assert success.
5. **Roll back partial inserts.** Whatever landed must be removed, or the queue entry reduced to the leftover — never both left in place with the full entry still queued.

## Queue-identity checks

1. **One authoritative identity per owed item.** Enumerate every construction site of the queue entry and confirm they agree on identity and type.
2. **Crash window.** Identify prepare/commit pairs and ask what happens if the process dies between them. If recovery derives a *new* identity instead of reusing the one already written, the same item is owed twice.
3. **Kind classification must not read prose.** Live and recovery paths write different human-readable reasons for the same event. Classify from the persisted entry type or an explicit field. A prose-keyed classifier files recovered entries in the wrong bucket, and the user cannot collect them through the matching command.
4. **Legacy/unknown records must stay reachable.** Default an unrecognised record to the kind that is always deliverable rather than dropping it; otherwise an old journal entry silently strands an item.
5. **Prove a kind is reachable in production, not just in a helper.** Grep for callers of the classifier. A classification function whose unit tests pass but which nothing calls fixes nothing.

## Business-logic checks

- **A deadline with a standing bid is a completed sale.** If the feature is described as having winners, confirm the expiry path settles to the winner and pays the seller, rather than refunding the bid and returning the goods.
- **Distinguish “unsold” from “sold but uncollected”.** These must not share a queue when the user-facing commands are different; verify by tracing which command can deliver which record.
- **Instant payout vs queued payout is a product decision, not a detail.** If money moves instantly at sale time, then no money-holding queue can exist; state that explicitly rather than designing around a contradiction. Ask the owner which model is intended before implementing either.

## Adversarial cases to add (mandatory)

| Case | Expected |
|---|---|
| destination holds a partial stack of the same item, less room than the delivery | nothing transfers, or the transfer is fully accounted for — never both |
| main slots full, armour/offhand empty | treated as **full**, not as having room |
| two small deliveries that only fit together | both delivered, decided against one cumulative snapshot |
| ledger write fails after the insert succeeded | delivered item is not re-queued as a duplicate; failure is recorded |
| process dies between prepare and commit | recovery produces exactly one owed entry, same identity as the live path |
| entry with an unrecognised/legacy kind | remains collectable through a defined command |
| aggregate/disjointness assertion | run over a **non-empty** population, and assert the expected size |

## Negative-control requirement

Every test written alongside a delivery fix must be shown to fail against the pre-fix implementation. Disable the fix, re-run, confirm a non-zero failure count, then restore and confirm green. Report both counts. A delivery test that passes both ways is measuring nothing — the commonest cause is a fixture that never reaches the failure branch, which is why the partial-stack and full-main-slots cases above are mandatory rather than optional.

Run mutation-based probes against a **clone**, not the tree a reviewer is reading: editing the pinned tree mid-review voids the review and wastes the round.

## Reporting

State separately: gate results, adversarial results, and which contract properties the suite still cannot reach. Do not present a green suite as evidence that item transfer is safe.
