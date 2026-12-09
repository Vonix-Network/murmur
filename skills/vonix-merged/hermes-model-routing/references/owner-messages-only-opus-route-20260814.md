# Owner Opus path: `/messages` only (2026-08-14)

Owner correction during the Isle of Berk `0.3.1-rc.3` Opus review: **`/messages` only, no `/v1`.**

## Observed transports (same host, different identities)

| Client | Base configured | Emitted path | Owner status |
|---|---|---|---|
| Claude Code 2.1.216 | `https://api.routera.one` (no suffix) | `/v1/messages` | Rejected |
| Direct HTTPS | same origin + `/messages` | `/messages` | Required |

A Claude Code debug line of `[API REQUEST] /v1/messages` is not owner-approved transport, even when HTTP 200 and `model=anthropic/claude-opus-5`.

## Working review method (this session)

1. Source the protected mode-0600 Routera Claude env file without printing values.
2. POST `https://api.routera.one/messages` with `x-api-key`, `anthropic-version: 2023-06-01`, exact model `anthropic/claude-opus-5`.
3. Probe first with a tiny prompt; require HTTP 200 plus a complete text block (`OPUS5_MESSAGES_OK` succeeded in ~3s).
4. For a repo review, do **not** ask this no-tools path to inspect the filesystem. Build a compact local evidence packet (source inject lines, mixin JSON, packaged `mods.toml`/class list/refmap presence, hashes) and put it in the user message.
5. Require `thinking.enabled` plus `max_tokens` headroom. A 200 with only a thinking block is incomplete.
6. Record route as `direct_https /messages`, never as Claude Code CLI evidence.

Do not append `/v1` or `/messages` to the Claude Code `ANTHROPIC_BASE_URL` origin. That client joins `/v1/messages` (or `/messages/v1/messages` if the base already ends in `/messages`).

## Historical note

Earlier notes treated Claude Code’s `/v1/messages` emission as the verified 2.1.216 join rule. That join rule is still how the CLI behaves. It is **not** the owner-approved Opus path after 2026-08-14.
