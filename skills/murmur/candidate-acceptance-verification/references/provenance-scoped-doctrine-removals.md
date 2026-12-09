# Provenance-Scoped Doctrine Removals

Use this reference when an owner asks to remove guidance from `SOUL.md`, durable memory, routing doctrine, or active skills while limiting the change to material manually added by Hermes/the owner and to a named semantic category.

## Contract

A removal candidate is valid only when all three predicates hold:

```text
provenance-confirmed AND explicitly-requested semantic category AND exact allowed path
```

A matching word is not enough. Terms such as `credential`, `token`, `secret`, `protected`, `auth`, or `route` can occur in unrelated domain procedures, effect-authority rules, examples, or preserved invariants.

## Inventory and provenance

1. Enumerate the live files in scope before editing. Record path, size, hash, frontmatter/name, ownership source, and whether a bundled, hub-installed, external, pinned, or user-owned counterpart exists.
2. Separate provenance classes:
   - **protected**: bundled, hub-installed, external, pinned, user-owned, or unknown-authority material;
   - **local/manual candidate**: curator-managed local content with evidence of the applicable manual addition;
   - **unproven**: present locally but lacking a reliable origin record.
3. Do not treat local presence, a loaded skill, an `Oro / Vonix` author field, or a prior worker assertion as sufficient proof by itself. Use installed-source comparison, immutable pre-edit snapshots, change manifests, or durable creation/edit records where available.
4. If provenance or ownership is ambiguous, leave the file unchanged and report `protected-blocked` rather than broadening the deletion set.

## Semantic scope

Write the requested removal category in plain language and in a machine-checkable form. For example:

- remove explicit credential-value handling prose;
- preserve domain authentication procedures;
- preserve approved-route/data-class boundaries;
- preserve owner/effect/verification/acceptance law;
- preserve route/model facts unless the requested category explicitly includes them.

Build an inclusion/exclusion table before drafting. Keep the following out of a credential-handling deletion unless explicitly requested and separately proven:

- domain/API authentication instructions and provider-specific setup;
- risk tables, owner authority, credential-change effect gates, and deployment/publication boundaries;
- approved-route, data-class, sensitive-ingress, and verifier-independence rules;
- model/provider identity, endpoint, API-mode, and transport facts;
- unrelated memory/profile facts and historical notes.

Prefer a surgical clause edit over deleting a paragraph. If a paragraph mixes target and preserved content, retain the preserved invariant and remove only the target clause. A candidate that removes an approved invariant is out of scope even if the deleted text contains a requested keyword.

## Candidate packet

Freeze an immutable candidate before review. The packet should contain:

- unique candidate ID and `supersedes` ID when replacing a prior draft;
- exact live baseline paths and hashes;
- exact candidate paths and hashes;
- deterministic unified diffs for every path;
- changed-path and excluded-path manifests;
- requested semantic predicate and provenance evidence summary;
- preserved invariants and explicit non-goals;
- operation count and canonical packet digest;
- statement that no credential values or private payloads were copied into the packet.

Keep baseline and candidate copies outside the active scan tree. Make the freeze artifacts immutable/read-only after writing. Never patch a frozen packet in place: any correction creates a successor with regenerated hashes, diffs, and digest.

## Gates before review

Run parent-owned deterministic checks against the exact pin:

1. Recompute the canonical packet digest using the declared recipe.
2. Verify every baseline copy matches the live file captured at freeze time.
3. Verify candidate and diff hashes and regenerate each diff independently.
4. Check that changed paths equal the declared operations; unchanged copied paths remain byte-identical.
5. Scan candidate artifacts for credential-shaped values without emitting matched content.
6. Check frontmatter/Markdown/reference integrity for edited skills.
7. Assert preservation markers for risk, owner authority, effect boundaries, independent verification, approved-route/data-class rules, and route/model facts.

A parent gate passing does not accept or authorize the live edit.

## Independent review and successor hygiene

Review only the exact frozen directory. The reviewer must be independent, read-only, candidate-pinned, and instructed not to inspect live profiles, config, environment variables, credentials, sessions, or unrelated paths. It should verify identity, scope, semantic preservation, and accidental deletion separately.

If the candidate is found to be too broad, stop the obsolete review and confirm no reviewer for that pin remains live before creating the successor. Do not run predecessor and successor reviews concurrently. The predecessor result—partial, clean, or advisory—cannot be reused for the successor.

After independent review:

1. Record the advisory disposition and every finding against the exact pin.
2. Obtain explicit owner approval of that exact pin; do not infer approval from the original cleanup request or a reviewer recommendation.
3. Apply only the approved paths through a reversible, ownership-checked write.
4. Recompute hashes and read back every changed file.
5. Run a fresh skill catalog/prompt-load/reference check. Any drift creates a successor and invalidates the prior review.

## Common failure modes

- **Broad lexical deletion:** removing every line containing a sensitive keyword. Fix: use semantic classification plus provenance and preserve domain/auth/effect rules.
- **Over-deleting a mixed sentence:** removing an approved route/data-class boundary along with a credential clause. Fix: rewrite surgically or reject the draft.
- **Reviewing a stale draft:** patching a frozen candidate after a reviewer starts. Fix: supersede, regenerate, and review the successor.
- **Overlapping reviewers:** launching a successor while the predecessor reviewer is still live. Fix: stop the obsolete reviewer, confirm the live set is empty, then dispatch the new review.
- **Conflating evidence with authority:** treating hashes, a green deterministic gate, or an advisory `approve` as write authorization. Fix: keep review, owner approval, application, and read-back as separate states.

The durable class skill remains the authority for the general acceptance state machine; this reference supplies the provenance-scoped doctrine-removal procedure and its negative cases.
