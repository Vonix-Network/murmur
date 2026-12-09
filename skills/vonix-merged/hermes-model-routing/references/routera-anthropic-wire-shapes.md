# Routera Anthropic wire shapes

Use this reference when configuring Claude Code, an Anthropic SDK, raw HTTP, or Hermes against Routera. These are separate clients and must not share base-URL assumptions.

## Verified public shapes

- Claude Code / Anthropic SDK base URL: `https://api.routera.one`
- Claude Code / Anthropic SDK emitted request: `POST https://api.routera.one/v1/messages`
- Raw Anthropic HTTP endpoint: `POST https://api.routera.one/v1/messages`
- OpenAI-compatible base URL: `https://api.routera.one/v1`
- OpenAI-compatible emitted request: `POST https://api.routera.one/v1/chat/completions`

## Claude Code

Configure the base URL as the origin, without `/messages` and without `/v1`:

```text
ANTHROPIC_BASE_URL=https://api.routera.one
ANTHROPIC_AUTH_TOKEN=<complete Routera rta_ key>
ANTHROPIC_MODEL=anthropic/claude-opus-5
```

Claude Code's Anthropic client appends `/v1/messages`.

## Hermes

Hermes custom provider configuration must explicitly use Anthropic mode. Preserve the provider's configured API mode and let Hermes normalize the URL for its adapter; do not blindly copy the Claude Code environment into Hermes or vice versa.

```yaml
routera_claude:
  api_mode: anthropic_messages
  # The installed Hermes route may persist the provider API as .../v1;
  # verify effective normalization before changing it.
```

## Evidence and auth gates

A successful catalog request is not a substantive route proof. For each client record:

- client and version;
- provider alias;
- exact model ID;
- API mode;
- configured base URL (redacted metadata only);
- emitted request path from redacted debug output;
- HTTP status and response completeness;
- credential state without credential values.

A 401 is an authentication/credential-validity blocker, not evidence of a bad path. A 404/path error is a transport-shape blocker. Do not conflate them.

Routera keys require the complete value returned at creation; a shortened dashboard prefix, revoked key, whitespace, quotes, or a key from another provider is not valid route evidence.

## Sources

- https://www.routera.one/docs/claude-code
- https://www.routera.one/docs/anthropic-messages
- https://www.routera.one/docs/hermes
- https://www.routera.one/docs/authentication
