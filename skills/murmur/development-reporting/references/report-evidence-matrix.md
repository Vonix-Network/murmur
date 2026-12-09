# Report evidence matrix

Use this matrix before drafting a recent-development report.

| Claim | Minimum evidence | Safe wording if evidence is missing |
|---|---|---|
| Work changed | source diff, artifact read-back, or live config read | `reported in session evidence; exact artifact not independently read back` |
| Local checks pass | fresh command output against the pinned candidate | `locally verified` |
| Candidate accepted | fresh independent verifier tied to the exact candidate | `candidate-only; independent acceptance unavailable` |
| Deployed/live | authorized effect record plus service/readiness/read-back evidence | `deployment not established` |
| Posted to Discord | send response plus target-channel history read-back | `publication-unverified` |
| Not already posted | target-channel history covering the relevant window and matching criteria | `not found in inspected history` |
| Current KB coverage | source-bound server/version identity, production read-back, registered retrieval tool, fresh representative probes | `research/inventory candidate only` |

## Conservative deduplication

1. Define the time window and channel ID.
2. Search Hermes history for candidate changes.
3. Inspect the actual target channel history/API when available.
4. Match on stable evidence: message ID, changed paths, artifact identity, topic, and timestamp—not just title wording.
5. If channel history is inaccessible, do not infer “not posted” from absent session-search results.
6. Record the evidence surface beside every inclusion and exclusion.

## Status distinctions

- `candidate`: local/staged work exists.
- `locally-verified`: deterministic gates pass.
- `accepted`: independent verifier accepted the exact frozen candidate.
- `deployed`: owner-authorized effect occurred and was verified.
- `announced`: target-channel send and read-back both passed.
- `publication-unverified`: no authoritative channel read-back.

A later status cannot be inferred from an earlier one.
