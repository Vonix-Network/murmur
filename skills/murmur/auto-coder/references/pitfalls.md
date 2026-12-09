<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Pitfalls

- Configuration claims, model names, trivial auth probes, and a running process do not prove substantive route health.
- Do not write “you are GPT-5.6 Sol” or “act as Opus 5”; invoke the actual route and assign only the work role.
- `delegate_task` and same-lineage warm sessions are not independent verification.
- A new worker after every tiny patch wastes orientation and cache; a reused worker after a material scope/role change invalidates lineage.
- Fixed usage/log paths can mix sessions; use unique paths outside the workspace and version control.
- `--dangerously-bypass-approvals-and-sandbox` and `--yolo` are convenience flags, not authority; forbid them for unattended runs unless an approved outer sandbox and named authority explicitly cover the risk.
- Grok Build is non-sensitive only; use its authenticated CLI, discover exact IDs with `grok models`, and do not use direct Routera/G0I Grok as a fallback.
- Do not send protected payloads through logged/ineligible routes. Missing approved classification or sensitive ingress route is `E-SENSITIVE-ROUTE`.
- A worker’s exit code, screenshot, HTTP 200, source presence, or cache percentage is not acceptance.
- A deployment wrapper can fail after staging, or stage into the wrong release path, while leaving the live service unchanged or partially prepared. Read back the release symlink, staged file existence, exact artifact hashes, supervisor state, PID/start time, and public route before retrying; never infer effect state from the wrapper exit alone.
- Provider failures, quota exhaustion, max-turn stops, context overflow, partial output, or missing durable packets are blockers, not success. Read the child transcript's terminal error before retrying; preserve the exact partial tree, inspect its diff, and run parent gates before resuming or routing it onward. If the model is unavailable or rate-limited, do not retry the same route immediately or lower the acceptance bar: obtain the owner-approved same-contract fallback when a session/provider switch is needed, prove the fallback route, resume the valid builder lineage when possible, and send only the frozen successor to an independent verifier. Never leave a child marked running or count its source inspection as delivered implementation.
- Never combine a Codex `-o <path>` output file with a prompt that asks Codex to write that same artifact.
- CLI flags, model IDs, auth stores, and provider economics drift; current `--help`, exact model inventory, and route probes outrank this skill.
