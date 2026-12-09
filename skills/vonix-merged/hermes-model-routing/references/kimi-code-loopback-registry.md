# Kimi Code loopback registry vs G0I model health

Use with `references/kimi-k3-g0i-kimi-code-cli.md`. Non-sensitive only.

## Registry must be live

`~/.kimi-code/config.toml` may say `source=apiJson(http://127.0.0.1:<port>/g0i-api.json)` and `kimi doctor` may be OK while that port is down.

**Before** `kimi -p`:

1. `curl` the configured registry URL.
2. Require HTTP 200 and a JSON body listing `kimi-k3`.
3. If curl fails, restore a static JSON server on that port or stop. Do not treat a hang as a K3 review.

Observed hang: `kimi -p` prints only `kimi version 0.34.0` then sits until timeout when the loopback registry is down.

## Separate CLI hang from G0I 529

After the registry is 200, probe the model with a tiny `POST https://api.g0i.ai/v1/chat/completions` (`model=kimi-k3`). HTTP 529 means G0I unavailable. Do not invent a Kimi review. Do not print keys.

Kimi Code print mode (`-p`) cannot combine with `--auto`/`-y`. A version banner plus timeout is not a verdict.
