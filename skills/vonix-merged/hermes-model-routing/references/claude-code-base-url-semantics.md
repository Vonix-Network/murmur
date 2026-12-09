# Claude Code base-URL path semantics

## Scope

Use this note when configuring or verifying Claude Code 2.x against a Routera Anthropic-Messages-compatible endpoint. It records client path construction, not provider health or entitlement.

## Verified client behavior

With Claude Code 2.1.216 and `ANTHROPIC_BASE_URL=https://api.routera.one`, the debug trace records requests to `/v1/messages`. Claude Code treats the environment value as the base/origin and appends the Anthropic Messages path itself.

With `ANTHROPIC_BASE_URL=https://api.routera.one/messages`, the same client records `/messages/v1/messages`; Routera returns `404 {"error":"route_not_found"}`. Do not append `/messages` or `/v1/messages` to the Claude Code base unless the installed client’s live debug trace proves a different join rule.

## Client/transport separation

- **Claude Code CLI:** configure the base as the approved origin (`https://api.routera.one` in the verified 2.1.216 behavior), then verify the emitted request path and exact model in a redacted debug log.
- **Direct HTTP fallback:** a hand-authored Anthropic Messages request may use a full endpoint such as `https://api.routera.one/v1/messages`, but that is a different transport and must be labeled as such. Never call it Claude Code evidence.
- An owner’s endpoint hypothesis, catalog listing, local login status, or configuration parse is route intent/metadata only. Substantive proof requires a complete non-sensitive response from the exact client/provider/API-mode/model tuple.

## A chat_completions-only provider cannot back Claude Code at all

Path construction is the second question. The first is whether the provider speaks the
protocol Claude Code emits: it always POSTs an Anthropic Messages body to `/v1/messages`.
A provider that serves only `api_mode: chat_completions` returns 404 on that path no matter
what the base URL is, so no amount of base rewriting makes it work. Probe both shapes and
read the status before designing a lane:

```bash
# Anthropic shape Claude Code will actually send
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$BASE/v1/messages" \
  -H "x-api-key: $KEY" -H 'anthropic-version: 2023-06-01' -H 'content-type: application/json' \
  -d '{"model":"<model>","max_tokens":8,"messages":[{"role":"user","content":"hi"}]}'
# OpenAI shape the provider may serve instead
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$BASE/v1/chat/completions" \
  -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
  -d '{"model":"<model>","max_tokens":8,"messages":[{"role":"user","content":"hi"}]}'
```

`messages` → 404 with `chat/completions` → 200 means the host is chat-only. Do not keep
re-pointing `ANTHROPIC_BASE_URL`; there is nothing to point at. Dispatch through a
`chat_completions` CLI wrapper instead, and record the finding so the next session does not
re-attempt the same base-URL experiment.

## Probe and acceptance rules

1. Source the protected route file without printing values.
2. Set only the client’s base/origin variable; do not duplicate path suffixes.
3. Enable a redacted debug destination and confirm the emitted path, provider alias, API mode, and exact model.
4. Require a complete structured response with model/usage identity before treating the lane as usable.
5. Record `404 route_not_found`, timeout, `429`, `502`, empty stream, `aborted_streaming`, missing `modelUsage`, and missing durable verdict as non-acceptance states. They are route evidence, not model rejection.
6. Keep the candidate pinned and effects withheld while transport is unresolved.

## Session evidence

The path distinction above was independently observed by comparing Claude Code debug traces for the two base values. The `/messages` direct probe did not produce a usable response, while the CLI-origin form reached `/v1/messages` but later encountered provider-side instability; neither outcome is an Opus acceptance verdict. This note preserves the durable path-construction lesson without claiming provider availability.
