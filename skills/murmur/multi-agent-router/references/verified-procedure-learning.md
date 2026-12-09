<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Verified procedure learning

For any non-trivial workflow that succeeds, the orchestrator MUST check whether the exact working commands, tool names, flags, namespaces, routes, or gates should be preserved in a skill/reference. If reusable, create or patch the smallest relevant skill using `verified-command-procedures`. Record only live-verified syntax and authoritative read-back evidence; label failed, stale, or unverified alternatives instead of publishing them. This applies across all domains, not only Minecraft or Pterodactyl.

| Invocation | Reference |
|---|---|
| Claude Code | `references/cli/claude-code.md` |
| Codex Terra/Luna/Sol | `references/cli/codex.md` |
| GrokBuild | `references/cli/grok-build.md` |
| OpenCode | `references/cli/opencode.md` |
| Packet schema | `references/contracts/packet-contracts.md` |
| Fan-out mechanics: model-id probes, two-wave dispatch, slot↔lane mapping, write/commit monitoring, truncation, kill-by-PID | `references/delegation-mechanics.md` |

### Agent Delegation — compact reference map

`agent-delegation` is the common delegation layer. Load only the branch needed for the current packet.
