# One model 401s in one surface but works in another

Use when a model answers in one Hermes surface (CLI, a particular profile, a widget) and returns
`401 invalid_api_key` / `authentication_error` in another (dashboard plugin, gateway, cron). The
model is not the variable — **the credential source is**.

## Resolve the credential chain before touching code

1. **Find the provider block and its key variable.** In the profile `config.yaml` a custom provider
   carries `base_url` and either an inline `api_key` or `key_env: VAR`. Note the exact `key_env`
   name — consumers reproduce it, so a mismatch downstream is a resolution bug, not a wrong key.
2. **Find every place that variable could come from**, in precedence order: process env, the
   profile `.env` (`<root>/profiles/<name>/.env`), the root `.env` (`<root>/.env`), and any
   credential store (`auth.json` provider entries). A key present in one scope and absent/stale in
   another is the whole explanation.
3. **Diff the same variable across profiles.** Two profiles often hold two different keys for the
   same provider; one gets rotated and the other silently keeps the dead one. Print **names and
   locations only** (`grep -c "^VAR="`, lengths, 3-char prefixes) — never values.
4. **Probe each candidate key yourself** with a minimal `POST {base_url}/chat/completions`
   (`max_tokens: 4`) and report the HTTP class only:
   - `200` → that key is live for that provider;
   - `401 invalid_api_key` → dead/rotated key, whatever the surface claims;
   - `404`/`400 model` → different problem (entitlement or model ID), see
     `references/account-scoped-entitlement-probes.md`.
5. **Probe a second provider from the same store** as a control. If only one provider 401s, the
   credential store is fine and one line is stale; if everything 401s, the store or env loading is
   broken (a different fix entirely).

Correlate the failing surface with its profile: a dashboard plugin or gateway serving profile X will
inherit X's `.env`, so "works in my terminal, fails in the app" usually means the terminal session had
the variable in its process env or was a different profile.

## Inline placeholder keys are a distinct failure mode

A provider block can carry an **inline `api_key` that is a stub** — 20-30 characters, often a truncated
or rotated-away value — while the working credential sits in the profile `.env` under a provider-named
variable. Symptoms: the surface 401s, the CLI says it is "not logged in", and the literal key in
configuration looks present, so nobody suspects it. Treat any inline key shorter than ~40 characters as a
placeholder until a probe proves otherwise.

Resolution order that works: collect every candidate (inline keys for the provider family, plus matching
variables from the profile `.env`), drop the short ones, then probe each survivor **directly against the
endpoint** and keep only a `200`. Report `len=` and location only.

For an Anthropic-compatible route the probe is `POST <base>/v1/messages` with `anthropic-version:
2023-06-01`, `anthropic-version` + `authorization: Bearer <key>` (and `x-api-key` as a second attempt, since
proxies differ), `max_tokens: 16`. Join carefully: if `base_url` already ends in `/v1`, append only
`/messages` — a double `/v1/v1/messages` 404s a perfectly good key and sends you hunting the wrong bug.

## Never declare a model absent from a filtered list

Enumerate the provider's **entire** catalogue before telling anyone a model is unavailable. A
`grep -iE 'claude|sonnet' | head` view hides entries, and "I did not see it in my truncated output" becomes
the false report "this provider does not serve it" — a claim the owner may act on. Print the full list.

Then confirm what actually answered by reading the `model` field of the response body, not the id you
requested: a proxy can report a different model, and a client banner naming a model is not evidence the
model replied. Client-side notices (retired-alias warnings, "consider switching to a newer model") come from
the client's alias map and say nothing about whether the routed id works — test the id.

## Secret handling (non-negotiable)

- Never print, paste, or summarize a key value; report `len=` and a 3-character prefix at most.
- Name the key, hand the owner a write-only path (`hermes -p <profile> config set-env VAR`, which
  prompts without echoing), and ask for confirmation in non-secret words.
- Back up the file before editing it (`cp .env .env.bak-<timestamp>`), change only the one line, and
  re-probe to prove the new value works. A credential-file edit is an R3 effect: it needs the
  owner's explicit go-ahead even when the fix is obvious.
- Reading another profile's `.env` to fix this one is a cross-profile credential use — surface it as
  a decision (rotate a fresh key instead), not as the default move.

## Reporting shape

State the measured split, not a theory:

- `profile A .env → VAR (sk_abc…) → HTTP 401 invalid_api_key`
- `profile B .env → VAR (sk_ff4…) → HTTP 200`
- `second provider from profile A → HTTP 200` (control)

Then: which surfaces consume profile A (so which are broken), the one-line fix, and the restart each
surface needs before it re-reads `.env`.

## Pitfalls

- Do not regenerate or debug the caller's HTTP client first; a `401 invalid_api_key` is about the
  value, not the request shape.
- Do not assume the root `.env` and profile `.env` are the same file — profile-scoped processes read
  the profile one.
- Do not "fix" it by editing code paths or adding a fallback key: that hides which profile is stale
  and leaves the gateway broken in a different way.
- Do not conclude the provider is down from one 401; a working key from another profile is proof the
  endpoint is healthy.
