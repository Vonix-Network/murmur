# Code-backed feature transfer

Use when an external agent application is a close functional reference for an owner-requested product. This produces an implementation handoff, not installation or acceptance authority.

## Inputs

Require the reference URL, exact source pin, target repository/candidate, existing requirements and lane registry, and the owner's intended everyday workflow. Keep credentials, private prompts and production payloads outside the study.

## Procedure

1. **Pin the real components.** Inspect the supplied repository first. If it is a conductor or installer, follow its component repository links and pin each relevant component separately. Use `web_extract(urls=[<pinned raw source URLs>])` or `read_file(path=<owned review source>)`; record hashes and inspected files. Label selected-source coverage honestly rather than claiming a whole-repository audit.
2. **Inventory code surfaces.** Read manifests, entrypoints, registration tables, UI markup, event handlers, config loaders and tests. Use bounded `search_files` queries for action registries, event listeners, dispatch functions and consumers. Extract literal tool/action sets programmatically when possible; reconcile claimed counts against code.
3. **Trace each feature end to end.** Record `UI/model producer -> request/schema -> authorization -> handler/effect -> event/consumer -> observable readback`. Distinguish native application tools from tools supplied by a third-party SDK. An HTTP acknowledgement may mean only queued; require a consumer-applied result before calling a presentation or action successful.
4. **Check lifecycle semantics.** Inspect startup/resume, interrupt, stale messages, reconnect, session switching, approval expiry, device changes, queue drain and terminal events. Distinguish fully completed speech from gaps between chunks. Do not copy silent duration limits, stale-state retention, global approval bypass or unsafe updater/cleanup behavior merely to match a demo.
5. **Inventory usable UI, not decoration.** Trace actual settings, voice/provider selection, session controls, permission details, media/notes navigation, presentation actions, diagnostics and accessibility. Preserve owner-selected designs and ordinary chat usability. Make camera/gesture features opt-in and provide one-handed, keyboard and pointer equivalents when the owner needs them.
6. **Count the reference's surface before calling anything a gap.** A reference demo is a subset of what it shows, and an owner who admires it is usually comparing *their* unseen product to the reference's *visible* proof. Enumerate the reference's actual capability cardinality from its source — how many designs, tools, providers, platforms, themes, commands — and enumerate the same count in the target from its own registry or exported list. A reference shipping four variants against a target that already exports forty is not a gap; it is an unadvertised asset, and the correct action is to surface and centre it, not to port the competitor's four. Getting this backwards rebuilds a stronger feature down to match a weaker one. Extract the count programmatically (the array literal, the registry table, the exported list) rather than trusting a README, demo video, or the number of items the reference chooses to display.

7. **Reconcile against the target.** Inspect the target's entrypoints, config and runtime before marking a gap. Classify `already_present`, `partial`, `missing`, `optional` or `safety_conflicting`; attach source evidence and keep runtime verification separate. For named personal tools, distinguish configured, initialized, discovered, callable and effect-verified states. An unlocated optimized-profile candidate remains unlocated; do not substitute a current profile and invent provenance.
8. **Make the work executable.** Give every relevant row a stable ID, source pin/file/line, target behavior, owning lane/card, dependencies, allowlist, success and negative gates, evidence state and authority boundary. Keep existing master requirements intact. Inspect the live board before adding cards; amend existing scope through a successor packet when a candidate is active.
9. **Exercise and hand off.** Run only reviewed, bounded checks authorized for this study. Report syntax checks, unit tests, rendered UI, model-to-tool calls and actual external connection probes separately. The implementation handoff names code paths and tests to port; it does not claim the product finished. Require target-native user-path rehearsal before switch-readiness claims.

## Feature row template

```json
{
  "id": "CAP-VOICE-DRAIN",
  "source": {"repository": "<url>", "commit": "<sha>", "path": "<module>", "lines": "<range>"},
  "target_behavior": "Follow-up capture begins only after the authorized reply fully drains",
  "target_state": "partial",
  "owner_lane": "<existing lane>",
  "task_id": "<actual returned ID>",
  "dependencies": ["<shared contract ID>"],
  "gates": ["positive active-voice case", "typed-chat must not open mic", "stale-generation refusal"],
  "evidence": [],
  "acceptance": "NOT_GRANTED"
}
```

## Completion conditions

- Every relevant capability has a code trace and explicit disposition.
- Every selected addition has an owning lane, dependency and checkable gate.
- No active pin was silently widened and no existing requirement was displaced.
- License compatibility, credential transfer, activation and production effects remain distinct gates.
- Unknown and unrun properties are visible; a source-only study is never labeled switch-ready.
