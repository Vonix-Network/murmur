# Custom Prompt and Durable Doctrine Candidate Gates

Use this reference when changing active Hermes `SOUL.md`, `MEMORY.md`, `USER.md`, custom system-prompt overlays, routing doctrine, or acceptance guidance.

## Contract

Treat the change as material doctrine/R4 even when the files contain no secret values. The owner may request the change, but Hermes still owns candidate identity, acceptance evidence, and effect separation.

```text
LIVE READ-ONLY BASELINE -> FROZEN CANDIDATE PACKET -> INDEPENDENT ADVISORY REVIEW
-> EXACT OWNER APPROVAL -> SCOPED LIVE EDIT -> HASH/ACTIVATION READ-BACK
```

Do not edit active prompt files while the advisory review is running. A provider-safe assertion reduces operational concern but does not replace an approved-route or data-class boundary.

## Freeze procedure

1. Identify only the active profile's prompt/memory paths. Do not silently edit sibling profiles, backups, release candidates, runtime configuration, sessions, or credential stores.
2. Re-enumerate each live path and record bytes, SHA-256, and the complete path list. Keep raw credential values out of the packet.
3. Create immutable baseline and candidate copies outside the active prompt tree. Include `proposal.md`, `candidate-packet.json`, one component diff per changed file, and a `supersedes` reference when replacing an older packet.
4. Generate canonical component diffs with GNU `diff -u` and explicit baseline/candidate labels. Preserve `\\ No newline at end of file` markers. Validate each stored diff by rerunning the exact command and comparing bytes; a hash alone does not prove the diff is parseable.
5. Hash the manifest after its final write. Make the freeze directory read-only before dispatch. Recheck that the live files still match the frozen baseline.

A packet should tell the owner what it contains: baseline copies, proposed copies, exact diffs, manifest/hashes, and the preserved-invariant list. It must not be described as a credential or live activation.

## Safe delta design

When removing credential-specific prompt clutter, preserve a short credential-neutral boundary such as:

> Send protected data only through an approved route whose data-class ceiling permits it; otherwise send only sanitized metadata.

Keep risk classification, untrusted-input handling, independent verification, acceptance/effect separation, owner-only effects, and route/data-class ceilings. Do not infer that a safe provider makes every future channel, fallback, prompt, log, or delegation route safe.

## Independent Sol advisory review

For material doctrine, use a fresh read-only exact Sol advisory run. Before substantive review, prove the client/provider/model with a bounded fixed-marker route probe and read back the transcript header plus durable marker. The substantive prompt must bind the exact packet SHA-256 and restrict the reviewer to packet files only; it must forbid credentials, environment/config inspection, sessions, logs, edits, restarts, deployment, publication, messaging, and credential effects.

Read back the complete structured JSON and confirm:

- exact `codex exec` / `routera` / `openai/gpt-5.6-sol` identity;
- packet SHA-256 and component identity;
- complete diff and invariant checks;
- `mutations_made: false` and withheld effects;
- `APPROVE_FOR_OWNER` or `BLOCK` marker.

An advisory `APPROVE_FOR_OWNER` is not acceptance or effect authority. A packet-integrity failure (for example, a missing no-newline diff marker) is a blocker even when direct baseline-to-candidate semantics look correct.

## Successor recovery

If the advisory requests an adjustment or finds packet corruption:

1. Keep the old packet and verdict immutable as historical evidence.
2. Create a new uniquely named successor packet with `supersedes`, fresh manifest/component hashes, regenerated canonical diffs, and an exact proposal.
3. Run deterministic packet/diff checks before dispatch.
4. Run a fresh exact Sol advisory against the successor; never reuse the predecessor review.
5. Obtain explicit owner approval of the exact successor packet before editing live files.

## Apply and read back

After approval, write only the approved bytes to the named active paths. Do not silently include config, provider, route, sibling-profile, backup, or runtime changes. Recompute each live file's bytes/SHA-256 and compare against the approved candidate. Read the files back and verify the preserved-invariant markers and exact replacement text. A gateway restart or runtime reload is a separate named owner-authorized effect; prompt-file presence is not activation proof.

## Report format

```text
Disposition: CANDIDATE | BLOCKED | APPLIED-READ-BACK
Scope: exact active paths and profile
Packet: path, supersedes, SHA-256
Delta: concise exact changes
Preserved: risk, route/data class, verification, acceptance/effect authority
Sol: route identity, marker, verdict, mutations/effects withheld
Read-back: bytes/SHA-256 and activation boundary
Owner action: exact approval or separate restart/effect authority
```
