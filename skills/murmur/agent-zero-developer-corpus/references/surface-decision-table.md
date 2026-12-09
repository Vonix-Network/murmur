# Integration-surface decision table

Synthesized from the official developer and guide topics.

## Select the smallest surface

| Need | First choice | Escalate when |
| --- | --- | --- |
| Small visible UI feature | Plugin | Lifecycle/core-tool/framework-owned behavior is required |
| Project-specific files, secrets, memory, instructions | Project | The behavior must be reusable across projects |
| Repeatable procedural expertise | Skill | The task needs an always-on role or policy |
| Broader role, tone, or behavior | Agent Profile | The work is a single procedure rather than a role |
| External tool/function | MCP | Another agent's reasoning/context is required |
| Agent-to-agent collaboration | A2A | Only a narrow tool call is needed |
| One workflow against a service | External API integration | Repeated tool discovery and permissioning justify MCP |
| Core lifecycle or prompt/tool integration | Extension | A plugin/project/skill/profile is sufficient |
| Protocol or transport change | Current source + DeepWiki | Never rely on a short handoff alone |

## Decision procedure

1. State the user-visible outcome and data boundary.
2. Choose the first-choice surface from the table.
3. Read the relevant topic reference and its source handoff.
4. Confirm the exact runtime surface in the current source.
5. Reject a broader surface when the narrow one satisfies the requirement.
6. Define disable/remove/rollback behavior before writing.
7. Test ordinary behavior, failure behavior, permission scope, and cleanup.
8. Publish only after the correct repository boundary and review evidence are complete.

## Evidence matrix

| Claim | Minimum evidence |
| --- | --- |
| Plugin loads | Manifest/structure check plus restart and visible behavior test |
| MCP works | Green connection/tool count plus low-risk real tool call |
| A2A works | Enabled server, current token/URL, low-risk request, correct project context |
| API integration works | Exact request/response, artifact read-back, dependency and secret-scope review |
| Notification works | Operation gate plus toast/history/group behavior in connected and fallback paths |
| WebSocket change works | Auth/CSRF, schema, reconnect, timeout, and duplicate-delivery tests |
| Skill works | Validation, semantic activation, ordinary task execution, and independent review |
| Contribution is publishable | Clean diff, secret scan, overlap search, tests, and correct public/private path |

## Hard stops

- Exact behavior is not confirmed in current source when the local doc defers.
- Credential scope or project policy is unknown.
- The candidate includes private data, secrets, local-only paths, or unreviewed dependencies.
- A worker, green status, or documentation example is being used as acceptance proof.
