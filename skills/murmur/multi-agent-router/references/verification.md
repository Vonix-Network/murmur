<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Verification

Parent checks `git status --short`, `git diff --stat`, exact diff scope, artifacts, and tests/builds independently. `error_max_turns`, empty result, or exit 0 with no diff is not completion; preserve the partial candidate and use the lifecycle reference.

### Codex reference

Load this only when invoking Codex. `codex` is the CLI-specific safeguard; `agent-delegation` owns the shared worker contract, while `hermes-model-routing` chooses Terra, Luna, or an explicitly authorized Sol lane.
