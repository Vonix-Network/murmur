# Acceptance-boundary negative-case matrix

Use this matrix during source review and verifier planning. It captures recurring defects found in multi-module rollback/audit candidates.

| Boundary | Required negative case | Fail-closed expectation |
|---|---|---|
| Default + configured cap | implicit radius/default is larger than configured cap | default first, then clamp/reject against configured cap |
| Authorization + count | raw rows include child categories caller cannot view | count/totals match the permission-filtered population |
| Partial executor dispatch | first batch runs, later submission rejects | preserve confirmed outcomes, mark only those IDs, leave batch recoverable/open |
| Sink retry exhaustion | sink fails through all retries and process restarts | durable retry/quarantine/read-back; never describe memory counter as durability |
| Payload persistence | command has quoted or secret-like arguments | sanitize before action construction/queue/storage; retain only minimum filter token |
| Mutator result | void mutator returns without read-back | label as attempted/completed call, not verified world-state success |
| Dirty-tree identity | new source file is untracked | bind file hash and path in candidate pin |
| Runtime proof | all builds pass | still require dedicated-server/user-path evidence when release quality needs it |

A verifier should report candidate defects separately from inherited residual defects and unavailable runtime evidence. A green happy path does not close the negative case.
