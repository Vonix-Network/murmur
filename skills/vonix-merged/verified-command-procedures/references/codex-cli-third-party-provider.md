# Codex CLI against a third-party OpenAI-compatible provider

Verified recipe for installing the Codex CLI and pointing it at a non-OpenAI provider that
speaks the Responses API. Long autonomous work is where the CLI earns its keep; the setup traps
below are what cost time.

## Install: package presence is not a binary

```bash
PREFIX=/home/<user>/.local/codex-cli
mkdir -p "$PREFIX"
npm install --prefix "$PREFIX" @openai/codex      # postinstall may be blocked
"$PREFIX/node_modules/.bin/codex" --version       # prints e.g. codex-cli 0.167.0
```

If npm reports the package's postinstall was blocked by script-approval policy, verify the
executable directly — `--version` answering with a real version string is the only proof the
native binary exists. Package presence alone does not.

## Provider config: `wire_api` has changed

Codex reads `~/.codex/config.toml`. A provider entry needs `wire_api`, and **older values are
rejected outright** in current builds:

```toml
model = "<exact-model-id>"
model_provider = "<name>"
model_reasoning_effort = "high"

[model_providers.<name>]
name = "<Display Name>"
base_url = "https://<provider>/v1"
env_key = "<ENV_VAR_NAME>"
wire_api = "responses"        # "chat" is refused: wire_api = "chat" is no longer supported
```

- The error is explicit and names the fix — read it rather than guessing a different key.
- Keep the credential in an environment variable named by `env_key`; never inline the value in
  the TOML, a prompt, or a log.
- `chmod 600 ~/.codex/config.toml`.

## Prove the endpoint speaks Responses before blaming the CLI

A provider that serves chat completions perfectly may still 404 the Responses endpoint the CLI
requires. Probe it directly, and only then dispatch:

```bash
curl -s -o /tmp/r.json -w "responses=%{http_code}\n" -X POST https://<provider>/v1/responses \
  -H "Authorization: Bearer $KEY" -H "content-type: application/json" \
  -d '{"model":"<exact-model-id>","input":"say OK"}'
head -c 200 /tmp/r.json
```

## Bounded read-only invocation

```bash
KEY=<from config> SEVENAPI_KEY="$KEY" <codex> exec \
  -m <exact-model-id> -s read-only --skip-git-repo-check --ephemeral \
  -C /tmp -o /tmp/out.txt - < /tmp/brief.md > /tmp/run.log 2>&1
```

- `-s read-only` for review work; never replace it with a bypass flag as a convenience.
- `-o <file>` captures the final message — the durable artifact is that file, not the log.
- `- < brief.md` feeds instructions on stdin, which keeps a long brief out of argv.
- `-C <dir>` pins the working root; `--ephemeral` avoids leaving session state behind.

Verify success by reading the output file for the promised content, not by the exit code. A
run that answers `SOL ROUTE OK` to a marker prompt has proven reachability only; it has not
proven context capacity, quota, or that a substantive task will complete.

## Model-id discipline

Providers serve the same family under different ids (bare `gpt-6.1-sol` on one route, a
vendor-prefixed id on another). Enumerate the provider's live `/v1/models` and use an id you
saw in that list. A marker probe proves only the id resolves — it does not prove the sibling
ids in the same family answer, so probe each one you intend to use.
