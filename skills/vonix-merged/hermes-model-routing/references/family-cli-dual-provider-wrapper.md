# Wrapping a family-specific CLI on both an Anthropic and a Responses route

Installing a CLI and pointing it at an approved provider is two separate problems:
**getting the native binary to exist**, and **getting the base URL shape right**. Both fail
in ways that look like an auth or capability problem.

## 1. `--ignore-scripts` leaves the native binary missing

A reproducible npm install that skips lifecycle scripts installs the JS wrapper but not the
platform binary, and the CLI then reports a bare "native binary not installed" while the
symlink exists. Install the pinned version, then run the package's own installer:

```bash
PREFIX=~/.local/share/<cli>; mkdir -p "$PREFIX"
npm install --prefix "$PREFIX" --ignore-scripts --no-audit --no-fund --save-exact \
  <package>@<pinned-version> --registry=https://registry.npmjs.org
node "$PREFIX/node_modules/<package>/install.cjs"     # the package's documented installer
"$PREFIX/node_modules/.bin/<cli>" --version           # must print a real version
```

Resolve the pinned version and integrity first
(`npm view <package>@latest version dist.integrity dist.tarball --json`) rather than
installing a mutable `latest`. Package presence is not installation; the `--version` output
is.

## 2. Base URL shape is provider-specific

Anthropic-shaped clients append `/v1/messages` themselves. Passing a base that already ends
in `/v1` produces a doubled path and a `404`, which reads like a wrong model or a dead key:

| Client expects | Correct base | Result if you append `/v1` |
|---|---|---|
| `ANTHROPIC_BASE_URL` | `https://host` (no `/v1`) | `POST /v1/v1/messages` → 404 |
| OpenAI-compatible SDKs | `https://host/v1` | `POST /v1/v1/chat/completions` → 404 |

Prove the shape with one bounded call and read the status, not the exit code:

```bash
curl -s -o /tmp/b.json -w '%{http_code}\n' -X POST "$BASE/v1/messages" \
  -H "x-api-key: $KEY" -H 'anthropic-version: 2023-06-01' \
  -H 'content-type: application/json' \
  -d '{"model":"<model>","max_tokens":8,"messages":[{"role":"user","content":"hi"}]}'
```

A `200` proves base + key + model together. A `404` on the doubled path and a `429` on the
right one together prove the shape is right and the account is capped — two different fixes.

## 3. Two routes, one launcher, no credentials in argv

Keep the credential out of the command line and out of the file. A tiny launcher selects the
route, exports the key into the child environment only, and preflights the model/provider
pair before exec:

```bash
ROUTE="$1"; shift
# resolve provider (+ expected api_mode) for the route, then:
python3 route-check.py "$PROVIDER" "$MODEL" >/dev/null || exit 2   # refuse a cache-miss pair
read -r BASE KEY < <(python3 -c 'read provider from config; print(base without /v1, key)')
export ANTHROPIC_BASE_URL="$BASE"
export ANTHROPIC_AUTH_TOKEN="$KEY" ANTHROPIC_API_KEY="$KEY"
exec "$BIN" --model "$MODEL" "$@"
```

Two wrappers (`<cli>-<providerA>`, `<cli>-<providerB>`) over one launcher keeps the key in
one place and makes a route mismatch impossible to reach by accident.

## 4. A hang on `--version` is not the API

The version flag needs no network. If `--version` hangs, the binary is waiting on stdin
(first-run onboarding/prompt), not on a provider. Test with `</dev/null` and compare the
wrapper against the bare binary before blaming the route:

```bash
"$BIN" --version </dev/null; echo "exit=$?"
```

## Boundaries

Configuring a second provider's route is not authorization to call it. If the owner has a
standing prohibition on a provider, ship the wrapper **inert** and say plainly that it is
configured but uninvoked, so the next session does not treat the config as permission.
