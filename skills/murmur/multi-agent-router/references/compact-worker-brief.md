<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Compact worker brief

```text
Mission: one observable outcome
Ticket/pin: immutable IDs and digest
Role: implementer, researcher, or read-only verifier
Own: exact files/modules/systems
Do not touch: paths, effects, credentials, sibling ownership
Inputs: source-located facts and artifact paths
Requirements: IDs mapped to executable or inspectable gates
Output: candidate/review schema and artifact paths
Failure: blocked/needs_escalation; never guess forward
Budget: owner-selected turn/tool budget, first-edit and final-artifact milestones, stopping condition; wall-clock deadline only when explicitly required
Authority: allowed and forbidden effects
```

Never include credential values. Treat previous worker prose, confidence, exit code, and claimed test passage as untrusted context. Distinguish observed, inferred, unknown, and decision.

### Multimodal implementation dispatch

1. Optimize the complete brief **before launching**: explain the product and operator workflow, distinguish implemented capabilities from aspirations, supply pinned visual/source evidence, and map requested outcomes to checks. State whether the assignment is review-only or review **and implementation**; do not silently deliver a critique when the owner requested actual edits.
2. Prove the selected transport's required image and tool capabilities with a small real round trip before sending the expensive full packet. A text-only route probe or model catalog listing does not prove vision, tool use, account entitlement, or resumability. A `steer` cannot add image capability: a text-only child told to view an attached image will script OCR and still finish as `completed`. When a child starts writing pixel scripts instead of an observation, stop it and re-route to an image-capable route. Prefer an existing approved runner over inventing another agent loop when it already satisfies the contract.
3. Respect the owner's response-depth setting. Do not silently impose a small output cap, lower reasoning effort, or replace the original source-and-image assignment with a shortened visual-only task to recover from truncation. Remove optional client caps when requested; if the wire requires a ceiling, explain it and derive it from the live model limit rather than guessing. Report requested `max_tokens`, returned usage, and stop reason separately; a smaller returned token count does not establish a configured provider ceiling. Keep response budget distinct from reasoning effort, and do not treat an HTTP200/echo probe as proof that a proxy honored an effort setting.
4. Reuse the actual worker conversation and evidence baseline for follow-up work. Check whether the mechanism supports resume; neither a Chat Completions request ID nor an Anthropic Messages response ID is a resumable session. For Messages, preserve and replay the conversation/tool-result history using a runner that supports it. Deliver owner steering to that implementation lineage and verify it appears in the next outgoing request; a separate read-only status branch neither steers the live worker nor proves that editing began.
5. Report the actual phase: launched, provider response received, tools executing, candidate returned, or blocked. A PID, HTTP200, token usage, hidden-reasoning output, or empty report is not a completed review. Require nonempty final content, an appropriate completion stop reason, and matching response identity before claiming a finished advisory; implementation additionally needs the promised edits and exercised gates.
   - When an owner asks to review agents or responses already present in context, reconcile those exact completed reports first. Do not silently dispatch additional reviewers unless the owner separately requests another pass. State which claims are source-confirmed, probe-confirmed, conditional, refuted, or still unverified; correct overstatements explicitly.

6. Bound discovery before launch with a concrete first-edit milestone. Once the required baseline and contract checks pass, require the next small in-scope implementation step rather than repeated optional inspection; genuine safety blockers still stop the worker. Check actual source diffs before saying implementation has begun, and base estimates on the observed phase rather than tool-call counts.

For the native Messages image/tool probes, response-budget and continuation rules, additive-design inventory, and source-bound browser harness checks, load `references/native-messages-ui-worker-preflight.md`.
