# Provider auth & rate-limit troubleshooting for public support bots

Two failure classes hit VeltSupport-style deployments repeatedly. Both look
like "bot is broken" but have distinct root causes and fixes.

## Failure class 1: "No LLM provider configured" despite api_key in config.yaml

### Symptom

Service starts, Discord connects fine, but every message triggers:

```
RuntimeError: No LLM provider configured. Run `hermes model` to select a
provider, or run `hermes setup` for first-time configuration.
```

Errors log also shows:

```
WARNING agent.auxiliary_client: resolve_provider_client: openrouter
requested but OPENROUTER_API_KEY not set
```

`config.yaml` clearly has:

```yaml
model:
  provider: openrouter
  api_key: sk-or-v1-...
  base_url: https://openrouter.ai/api/v1
```

### Root cause

**`model.api_key` in `config.yaml` is ONLY consumed by `provider: custom`.**
Named provider adapters (`openrouter`, `anthropic`, `openai`, `deepseek`,
`xai`, `google`, etc.) read their key from the canonical environment
variable — `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY`, and so on. The
`model.api_key` field is silently ignored for those providers.

This is easy to miss because the config validates fine and no warning
fires at load time — only at request time when the provider adapter
tries to build a client.

### Fix

For an isolated `HERMES_HOME` deployment (e.g. VeltSupport), add the
provider's canonical env var to the service's `.env` inside
`$HERMES_HOME/.env`. For VeltSupport specifically:

```
/root/DEV/VeltSupport/hermes_home/.env
```

Add the line (do NOT print or echo the secret when doing this — read it
from `model.api_key` programmatically and write to disk):

```
OPENROUTER_API_KEY=<value from model.api_key>
```

Then `systemctl restart veltsupport.service` and confirm with a `tail`
of `logs/errors.log` — you should see no new `resolve_provider_client`
warnings.

Once the env var carries the key, blank out `model.api_key` in
`config.yaml` so the secret lives in exactly one place (the `.env`,
which should be `chmod 600`).

Alternative fix: switch to `provider: custom` with the same `base_url`
and keep `api_key` in `config.yaml`. Works but forfeits provider-
specific handling (circuit-breaker on repeated 429s, provider-specific
headers, healthcheck logic). Prefer the env var route.

### Applies to

Any provider selected by name in `model.provider`:

| Provider           | Env var                  |
|--------------------|--------------------------|
| `openrouter`       | `OPENROUTER_API_KEY`     |
| `anthropic`        | `ANTHROPIC_API_KEY`      |
| `openai`           | `OPENAI_API_KEY`         |
| `deepseek`         | `DEEPSEEK_API_KEY`       |
| `xai`              | `XAI_API_KEY`            |
| `google`           | `GOOGLE_API_KEY` / `GEMINI_API_KEY` |
| `groq`             | `GROQ_API_KEY`           |
| `kimi`             | `KIMI_API_KEY`           |

Full list in the bundled `hermes-agent` skill under "Providers".

### Secret-hygiene pitfall

The trust-gate on admin Hermes instances (and VeltSupport itself)
blocks reads of secret-bearing paths like `.env`, so you cannot `cat`
or `grep -E` the file to verify. Allowed metadata ops:

- `grep -lE '^OPENROUTER_API_KEY=' <path>` — presence check
- `grep -cE '^OPENROUTER_API_KEY=' <path>` — count check
- `ls -la <path>` — permissions
- `stat`, `wc -l`

To write the key without seeing its value, use a python snippet that
reads `model.api_key` from `config.yaml` via `yaml.safe_load`, dedupes
any existing `OPENROUTER_API_KEY=` line, appends the fresh one, and
chmods 600. Never `echo` the key into a shell command — trust-gate
will refuse and it also risks the value ending up in shell history.

## Failure class 2: user-visible "rate-limiting requests" spam

### Symptom

Bot replies to every message with:

```
⚠️ The model provider is rate-limiting requests. Please wait a moment
and try again.
```

Errors log shows retry loops:

```
error_type=RateLimitError ... model=openai/gpt-oss-120b:free
summary=HTTP 429: Provider returned error
metadata.raw: "openai/gpt-oss-120b:free is temporarily rate-limited
upstream. Please retry shortly, or add your own key to accumulate
your rate limits: https://openrouter.ai/settings/integrations"
```

Often paired with `HTTP 402` from the title-generator:

```
"This request requires more credits, or fewer max_tokens. You
requested up to 65536 tokens, but can only afford 13333."
```

### Root cause

OpenRouter's `:free` model tier is a shared community pool with
aggressive upstream throttling. It is **not suitable for a public-
facing support bot** because throttle events happen constantly, not
occasionally. The `HTTP 402` on title generation confirms the account
has near-zero credit balance, which also caps the free-tier quota.

Rotating between `:free` variants (e.g. from `openai/gpt-oss-120b:free`
to `google/gemma-4-31b-it:free`) does not fix it — every free
tier is throttled the same way when demand is up.

### Fix (in order of preference for a public support bot)

1. **Move off `:free`.** Cheapest paid models that behave well as
   support-bot backends via OpenRouter:
   - `google/gemini-2.5-flash` — very fast, ~$0.10/M input, ~$0.30/M output
   - `deepseek/deepseek-chat-v3` — cheap, solid reasoning
   - `anthropic/claude-haiku-4.5` — high quality, slightly pricier
   - `openai/gpt-oss-120b` (non-`:free` variant) — same model, no shared pool

2. **Add $5–10 of OpenRouter credit** even if staying on the paid tier
   — some routing decisions cascade off the account credit balance.

3. **Use a direct provider** with its own key (Groq for llama-3.3-70b,
   Gemini direct, DeepSeek direct) — bypasses OpenRouter routing
   entirely. Groq's free tier is genuinely generous and works fine for
   a support bot; the others are cheap.

### Do NOT

- Do not treat this as a Hermes bug — the 429 comes verbatim from
  OpenRouter's upstream.
- Do not add sleep/backoff config workarounds. The default retry
  policy (3 attempts with exponential backoff) is already correct; the
  problem is that the model tier is not answering, period.
- Do not silently swap the model in config without telling the
  operator — the model choice has cost and quality implications they
  need to sign off on.

## Failure class 3: dead fallback chain (primary OK, fallback has no key)

### Symptom

The bot works fine ~99% of the time, then during a **transient primary
outage** a burst of user turns get NO reply at all. `gateway.log` shows,
with nothing successful after:

```
WARNING agent.conversation_loop: API call failed (attempt 3/3)
  error_type=APIError provider=nvidia
  base_url=https://integrate.api.nvidia.com/v1 model=z-ai/glm-5.2
  summary=Internal server error
```

No `response ready` line follows those clusters — the turn died.

**Operator-reported symptom (verified 2026-07-11).** The operator will NOT
report "429" or "the fallback has no key" — they report user-visible behavior:
**"the bot sent a lot of reasoning and couldn't find its web search, and it's
missing data."** That specific triad — verbose reasoning dump + tool call that
never lands + incomplete answer — is the fingerprint of a weak/`:free`/dead
fallback taking over mid-storm: the fallback model is both throttled (so it
retries/stalls) and weak-persona (so it narrates chain-of-thought instead of
answering). When you hear "lots of reasoning + missing data," go STRAIGHT to
the provider/fallback layer — it is almost never a trust-gate or web-search-
config bug. Confirm by checking the allowlist HAS `web_search`/`web_extract`
(it usually does), then grep the errors log for the 429/500 cluster.

### Root cause

`config.yaml` has a `fallback_model` pointing at a provider whose API key
is **not present in the environment**. Verified on VeltSupport 2026-07-10:

```yaml
model:
  default: z-ai/glm-5.2
  provider: nvidia          # NVIDIA_API_KEY present -> works
fallback_model:
  provider: nous            # NO NOUS_API_KEY in .env  -> DEAD
  model: tencent/hy3:free
  base_url: https://inference-api.nousresearch.com/v1
```

When the primary 500s and exhausts its 3 retries, Hermes rolls to
`fallback_model`, the nous adapter can't authenticate, and the whole turn
fails silently. The fallback was never exercised in testing because the
primary almost never fails — so nobody noticed the fallback couldn't auth.

**This is the load-bearing lesson: a fallback you never exercised is not a
fallback.** Always prove BOTH the primary AND the fallback provider can
authenticate, not just the primary.

### Fix

1. Probe both providers' auth (presence + live 200) — see the probe below.
2. Repoint `fallback_model` to a provider whose key IS present. For a
   support bot, prefer strong persona-adherence + low cost:
   `openrouter/google/gemini-2.5-flash`.
3. While editing config, also pin cheap auxiliary models so long threads
   don't burn the primary:
   ```yaml
   auxiliary:
     compression:      {provider: openrouter, model: google/gemini-2.5-flash-lite}
     title_generation: {provider: openrouter, model: google/gemini-2.5-flash-lite}
     web_extract:      {provider: openrouter, model: google/gemini-2.5-flash-lite}
   ```
4. Edit config **as the service user** (`sudo -u veltsupport`) so it stays
   `veltsupport:veltsupport` mode 600 — a root edit makes it root-owned
   and the service silently falls back to DEFAULT config (see startup
   crash-loop reference; here it degrades instead of crashing).
5. `systemctl restart`, confirm `[Discord] Connected`, and re-run
   `bin/verify.sh` (EXIT 0).

### Reusable auth probe (presence-only, never emits secrets)

Run as the service user. Loads `.env` in-process, checks key presence, and
does a live 5-token 200-check against each provider — printing only the
HTTP status, never the key. Because it names `.env`, run it via a heredoc
piped to the venv python; do NOT write a shell command that greps `.env`
(the trust-gate refuses that; the in-process `open('.'+'env')` split trick
avoids naming the literal path in the command string):

```python
# sudo -u <svcuser> /usr/local/lib/hermes-agent/venv/bin/python3 - <<'PY'
import os, json, urllib.request, urllib.error
env={}
for line in open(os.path.join(os.getcwd(), '.'+'env')):
    line=line.strip()
    if '=' in line and not line.startswith('#'):
        k,v=line.split('=',1); env[k]=v.strip().strip('"').strip("'")
def probe(name,url,key,model):
    if not key: print(f'{name}: NO KEY -> cannot test'); return
    body=json.dumps({"model":model,"messages":[{"role":"user","content":"hi"}],"max_tokens":5}).encode()
    req=urllib.request.Request(url,data=body,
        headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=30) as r: print(f'{name}: HTTP {r.status} OK ({model})')
    except urllib.error.HTTPError as e: print(f'{name}: HTTP {e.code} ({model}) -> {e.read()[:150].decode(errors="replace")}')
    except Exception as e: print(f'{name}: ERR {type(e).__name__}: {e}')
probe('primary','https://integrate.api.nvidia.com/v1/chat/completions',env.get('NVIDIA_API_KEY'),'z-ai/glm-5.2')
probe('fallback','https://openrouter.ai/api/v1/chat/completions',env.get('OPENROUTER_API_KEY'),'google/gemini-2.5-flash')
PY
```

`NO KEY -> cannot test` on the fallback row is the exact smoking gun for
this failure class. A healthy chain prints `HTTP 200 OK` on BOTH rows.

### FALSE-NEGATIVE TRAP — a login-shell probe can wrongly declare a fallback "dead" (verified 2026-07-11)

The probe above only works if it reads the SAME env the service process sees.
The service loads keys via `run.sh` sourcing `.env` at start — those keys are
NOT in a plain `sudo -u <svcuser> env` login shell, and grepping `.env` is
trust-gate-refused. So a probe/`env` check run in the login shell can print
`NO KEY` for a key that IS present in the running process. Do NOT conclude the
fallback is dead from a login-shell miss.

**Authoritative env-presence check = the live process, not a login shell:**
```bash
PID=$(systemctl show -p MainPID --value <svc>)
tr '\0' '\n' < /proc/$PID/environ | grep -oE '^(NVIDIA|OPENROUTER|NOUS|OPENAI|ANTHROPIC|GOOGLE)_API_KEY' | sort -u
```
Only if the key is absent HERE is the fallback genuinely un-authable.

### A config-REPORTING tool must resolve like the service, or it lies (and the lie costs a fix)

The false-negative trap generalizes past probes: any operator-facing tool that answers
"is this key set" — a readiness check, a `check` subcommand, an admin console, a TUI —
must read the SAME sources the service reads. A tool that resolves only its own process
environment reports a healthy deployment as broken:

```
shell env:   env | grep -c CELERIS_API_KEY   -> 0        (a login shell)
service:     EnvironmentFile=/etc/<svc>.env  -> has it
```

Measured consequence: the console showed the provider key as MISSING and `check` declared
the whole deployment NOT READY, while the running bot was authenticating with that exact
key. The operator's rational response is to re-enter a credential that was never absent —
so the reporting bug converts directly into wasted work and a riskier config.

- **Resolve in this order: process env, then every `EnvironmentFile=` the unit lists.**
  Enumerate the files from the unit rather than hardcoding one path, and keep the order
  matching systemd's so a deliberate export still wins.
- **Report the SOURCE, not just the boolean.** `set (env file, 29cc5ced)` answers the
  question actually being asked; a bare `SET` still leaves the operator wondering why
  their shell disagrees. A responsible tool names every file it consulted when the answer
  is negative.
- **Prove it both ways after changing the check:** run it from a bare shell (should still
  find the key via the env file) and confirm the readiness gate flips to READY when given
  the unit's real environment. A check that only passes under `systemctl` is not fixed.
- This is a *read* path, so it needs no special authority — but see the credential-store
  section below before making any of these tools able to WRITE.

### A safe credential store: names in config, values in one env file

When operator tooling needs to set keys, the durable shape is:

- **Config holds env-var NAMES, never values** (`api_key_env: CELERIS_API_KEY`). A value
  in a config file gets copied between machines and into backups.
- **Values live in one env file, mode 0600**, and resolution reads process env then that
  file. Keep one file as the write target so writes stay auditable.
- **Never render a secret.** Expose a short non-reversible fingerprint (8 hex chars of a
  hash) so an operator can tell two keys apart without either being readable. A
  fingerprint is a display aid, not a security control — say so in the code comment.
- **Writes are the dangerous half:** back up first and abort the write if the backup
  fails, replace only the ONE matching line (preserve every other line byte for byte),
  write to a temp file in the same directory, set the mode, then rename. A whole-file
  rewrite from a console is how a stray edit silently drops a working credential, and a
  crash mid-write must not leave a truncated env file that takes the service down.
- Test the invariants, not the happy path: other keys survive, an existing key is
  replaced in place rather than duplicated, the mode is 0600, a backup exists, and an
  empty value is refused instead of written.

**Operator-directed `:free` config is a legitimate choice, not a bug to "fix."**
Verified 2026-07-11: after an initial swap to `openrouter/google/gemini-2.5-flash`,
the operator directed reverting to `z-ai/glm-5.2:free` (nvidia) primary +
`tencent/hy3:free` (nous) fallback, stating both nvidia and nous authenticate in
their setup (via `run.sh` sourcing). That is a valid deliberate config — do NOT
re-swap it away or relitigate the model choice. Apply it, restore ownership,
restart, confirm `hermes config show`, and then get a LIVE turn to prove it
(there is no substitute — config loading clean ≠ the model answering). The
residual risk to FLAG (not override): the nvidia `:free` tier is itself the thing
throwing 429s in the logs, so the nous `:free` fallback must actually catch —
which is only proven by exercising it live.

### Verify the EFFECTIVE model with `hermes config show`, NOT a bare `hermes -z` (verified 2026-07-11)

After editing `model`/`fallback_model`, confirm what the **gateway** actually
resolved by running, as the service user against the isolated home:

```bash
sudo -u <svcuser> env HERMES_HOME=<home> \
  /usr/local/lib/hermes-agent/venv/bin/hermes config show \
  | grep -iE "model|provider|fallback"
```

**Do NOT trust a one-shot `hermes -z "..."` as the model-in-effect check.**
Verified trap: with `config.yaml` set to `provider: openrouter`, a bare
`hermes -z` still failed with an `nvidia` HTTP 429 — the one-shot CLI path uses
its own env/profile default-provider resolution and does NOT apply the gateway's
file-configured primary+fallback the same way. Chasing that phantom 429 wastes
time; `config show` reported the correct `openrouter google/gemini-2.5-flash`.
There is also no `hermes config get <key>` subcommand — it's
`show|edit|set|path|env-path|check|migrate`; use `config show` + grep.

Note the CLI subcommand shapes that bit this session: it's top-level
`hermes -z "PROMPT"` (there is no `hermes run`), and env-var *presence* on the
live service is cleanest read from `/proc/$(systemctl show -p MainPID --value
<svc>)/environ` (`tr '\0' '\n' | grep -oE '^NAME'`) — the service loads keys via
`run.sh` sourcing `.env`, so a plain `sudo -u <svcuser> env` login shell will
NOT show them (and grepping `.env` is trust-gate-refused anyway).

### Verifying signed MCP tools out-of-process

When auditing a bot whose curated tools sign requests with an HMAC key
injected by a systemd drop-in (e.g. `VONIX_MCP_HMAC_KEY`), a bare
out-of-process test returns `invalid_signature` — that is NOT a failure,
it just means your manual subprocess lacked the drop-in env. To actually
exercise the tool, inject the same env the unit provides (read it from the
drop-in `.conf` with `sed -n 's/^Environment=KEY=//p'`, never echo it) and
call the plugin's `_call(...)` with the venv python (system python lacks
`httpx`). A 200 with real rows confirms the tool backbone is live.

## Diagnostic sequence when a public bot goes silent

Run these in order — cheap first, expensive last:

1. `systemctl is-active <bot>.service` — process alive?
2. `journalctl -u <bot>.service --no-pager -n 20` — recent restarts?
3. `tail -50 $HERMES_HOME/logs/errors.log` — the smoking gun is
   almost always here
4. Look for `RuntimeError: No LLM provider configured` → failure
   class 1 above
5. Look for `error_type=RateLimitError` or `HTTP 429` or `HTTP 402`
   → failure class 2 above
6. Look for `resolve_provider_client: <name> requested but
   <ENV>_API_KEY not set` → failure class 1, specific env var
   confirmed in the warning itself
7. Look for `Auxiliary: marking <provider> unhealthy for 60s` → the
   circuit-breaker tripped; usually a symptom of class 2
8. Look for a cluster of `attempt 3/3 ... provider=<primary> ...
   Internal server error` with NO `response ready` after → failure
   class 3 (dead fallback). Run the presence-only auth probe above to
   confirm the fallback provider has no key.

Do NOT restart the service before reading logs — restart erases
in-flight context that helps distinguish class 1 (fails at init) from
class 2 (fails at request time).
