# Comparing provider routes for Nyx

How to answer "is model X on provider Y better than what we run now" with evidence instead
of impressions. The comparison drives a real pipeline (tools, trust gate, budget), so it
must be isolated from the live route and measured in one window.

## 1. Locate the credentials without printing them

Provider blocks in the Hermes `config.yaml` can carry the key INLINE. Search for the
BLOCK NAME, then extract programmatically and write to a file:

```python
# prints only base_url and key length/prefix — never the value
key = ...  # parsed from the provider block
pathlib.Path("provider.env").write_text("PROVIDER_API_KEY=%s\nPROVIDER_BASE_URL=%s\n" % (key, base))
```

Ship it, then strip CR and set ownership so only the service user can read it:

```bash
scp provider.env vonix:/etc/nyx-provider.env
ssh vonix "sed -i 's/\r$//' /etc/nyx-provider.env; chown root:nyx /etc/nyx-provider.env; chmod 640 /etc/nyx-provider.env"
```

Put it in `/etc`, NOT `/root`: `/root` is 0700, so the `nyx` user gets `Permission denied`
sourcing a file it can otherwise read. A CRLF-authored env file injects `\r` into the URL
value and every call fails with `URL can't contain control characters`.

## 2. Resolve the real model id from the provider catalog

`GET <base_url>/models` with the key, then filter for the family. Providers routinely
namespace ids: the same model appears as `deepseek/deepseek-v4.1-flash-1017` on one router
and `deepseek-v4.1-flash` on another. A probe must use the catalog id, and a
`POST /chat/completions` fixed-marker call proves the id end to end before any pipeline run.

## 3. Build an ISOLATED config — by line editing, not regex

`NYX_CONFIG` selects the config file, so a temp copy isolates the run completely. Build it
by walking the YAML by top-level section and replacing single keys in place. A regex over
the whole file silently ate the provider block once (an allowed-list pattern matched too
much) and produced an empty provider section that only failed later at construction.

What the temp config must change:

- `agent.model` → the catalog id
- `agent.base_url` → the provider's v1 URL
- `agent.fallback_models: []` → isolate, so a failure reads as a failure instead of
  silently rerouting and flattering the result
- `provider.name`, `provider.api_key_env` → the new env var
- `provider.allowed_model_ids` → ONLY the tested model
- `provider.keypool_state_path` → a distinct state file, or the test retires real keys

Verify before running: load the config and assert model, base_url, allowed list, empty
fallback, and `len(provider.api_key_entries()) == 1`.

## 4. Run it through the real pipeline, detached

Reuse the probe runner's discipline: source env files INSIDE the shell and pass only
variable NAMES to `sudo --preserve-env`. A copy of the standard runner plus
`NYX_CONFIG=<temp>` and the new key names in the preserve list is enough; a new key that is
missing from that list fails as `config not ready: env <KEY> is not set` while the live
service is fine.

Same five questions for both routes, in the same window, detached, with the log captured to
a file per route.

## 5. Read the numbers honestly

Report per question: elapsed, tool count, and answered/failed. Then check the logs for
retries (`429`, `falling back`, `rotating`) — a route that looks faster may simply be
losing fewer rate-limit retries, and a route that looks slower may be paying for them.

Measured example, same five questions, same hour:

- CloseRouter `deepseek/deepseek-v4.1-flash-1017`: 5/5 answered, 185 s total, **53 tool
  calls**, no rate limiting.
- Live route (Token Harbor primary → G0I fallback): 5/5 answered, 144 s total, **68 tool
  calls**, 40 logged 429s while still finishing.

So the live route won wall clock but spent 28 % more tool calls; on this pipeline fewer
rounds is the efficiency signal that matters, because each round re-sends the whole
context. Report both columns and let the owner choose the trade.

## Benchmark the provider DIRECTLY (isolates model speed from round count)

A pipeline comparison answers "which route serves these questions better". It does not tell
you whether the model or the round count is slow. Add a raw bench: same prompt, fixed token
cap, no tools, three calls per route, report the median.

```python
PROMPT = "State in one short sentence what a Minecraft smithing template is."
for base, env, model in ROUTES:            # one row per route
    for _ in range(3):
        # POST {base}/chat/completions, max_tokens=64, temperature=0
        times.append(measured_ms)
    print(label, times, statistics.median(times))
```

Measured on one box, same hour: alternate router **2.0 s median** (1.6/2.1/2.5), incumbent
provider **3.6 s median with wild variance** (1.2/3.6/4.6), and the throttled key failed in
0.3 s with 402/429 — a fast error, not a fast answer.

Then do the arithmetic that explains the user's complaint:

```
turn ≈ model calls per turn × per-call latency
     ≈ 8–12 calls × 3.6 s ≈ 30–55 s     (observed)
     ≈ 8–12 calls × 2.0 s ≈ 17–32 s     (the faster route)
```

So "turns are slow" has three distinct causes and they need three different fixes: retries
(seen as repeated 429/falling-back lines), round count (tool calls per turn), and per-call
latency (the bench). Fixing one and re-measuring does not move the others — say which one
you fixed and what the remaining cost is.

## Diffusion-model lanes (Inception / Mercury) — timer and cache traps

A diffusion LLM (e.g. `mercury-3` at `https://api.inceptionlabs.ai/v1`, key
`INCEPTION_API_KEY`) is a different animal in two ways that break a naive bench.

**Small `max_tokens` returns `content: null`. The diffusion model spends its token budget
on reasoning first and the visible answer only after. At `max_tokens=64` the response came
back with `finish_reason=length` and empty content while `completion_tokens_details`
reported all 61 tokens as `reasoning_tokens`. The route is not broken and the model is not
silent — the cap is. Use a realistic cap (512–2048) in the bench and in the pipeline config.
Measured at sane caps: 395–616 ms per completion, roughly 10× faster than the router's
~4 s for the same fixed prompt.

**Prefix caching is automatic and needs no request parameter.** `usage.prompt_tokens_details.cached_tokens`
reports what was served from cache, billed at the model's `input_cache_reads` rate; the API
exposes no TTL and no pin/invalidate. A small probe showed cached=9 tokens on a 331-token
prompt — short prompts barely exercise the cache. The lever is PREFIX STABILITY, not a flag:
keep the system prompt and tool schemas byte-identical across calls and turns (do not
inject dates/per-turn tokens at the head), and log `cached_tokens` per turn to see the hit
ratio on the real multi-thousand-token prefix. On a free/allowance tier the cache is the
difference between eating free tokens and staying within them.

Measured full-pipeline totals, same five questions, same window: Inception ~61 s total vs
CloseRouter ~118 s, with one question where the slower lane was faster — report the table,
not just the average, and note a per-question split instead of a single winner.

## 6. Quality is a judgement, not a score

Read the answers. Typical split seen: the alternate route was better calibrated on an
absence claim ("I can't confirm that X drops Y" instead of "no — X doesn't drop Y") while
the live route was crisper at leading with the conclusion. Note that a different model
complies with the reply-shape prompt rules differently — narration that the code strips for
one route still shows in the other's draft.

Also check the route's non-model lanes: one provider answered item/quest lookups correctly
while its web-search backend returned `<title>Error</title>` fragments. That is a route
caveat to state, not a mystery to average away.

## 7. Clean up

The temp config, the probe scripts and the per-route logs are scratch. Remove them, keep
the two evidence logs long enough to quote, and leave the live `/etc/nyx.env`, `nyx.yaml`,
and `keypool*.json` untouched — an isolated comparison must not retire production keys or
advance a production route. Promoting a route is a separate owner decision.

## 8. Promoting a compared route to primary — three gates, each a full outage

A comparison config is isolated; the live config is not. Moving the winner into
`/opt/nyx/etc/nyx.yaml` touches the running service, so validate BEFORE the restart and
expect these three failures in this order — all three hit in one session and left the bot
down for ~6 minutes:

**Gate 1 — the gateway's worker env allow-list.** `bin/gateway.mjs` builds the child
environment from an explicit array (`workerEnvironment()`), not from `process.env`. A key
that is present in the unit and absent from that array simply does not exist for the worker:
readiness fails with `config not ready: env <KEY> is not set` while `systemctl show` proves
the variable is there. Add the key (and its `_BASE_URL` sibling, if the provider needs one)
to that array and `node --check` the file.

**Gate 2 — how the key reaches the unit.** Adding a second `EnvironmentFile=` for a
root-only `640` file did not deliver the variable. The reliable path is the file systemd
already loads: append the key to `/etc/nyx.env` (root:root 0600 is fine — systemd reads it
as root) and leave the provider-specific file only for probe tooling.

**Gate 3 — every fallback model must be in `allowed_model_ids`.** `build_llm_chain` refuses
a fallback the provider is not allowed to serve, which is correct: keep BOTH ids — the new
primary and the fallback model — in the list when switching. Without it the worker raises
`ModelNotAllowed: fallback model '…' is not in allowed_model_ids [...]`.

**Diagnosis.** `systemctl` reports only `Main process exited, code=exited, status=78/CONFIG`
plus a restart counter, and after five fast retries `Start request repeated too quickly`.
The real message is the worker readiness error appended to `/var/log/nyx/gateway.log` — read
that file, not `journalctl`, for anything 78/CONFIG.

**Pre-flight instead of discovery.** With the service env sourced, load the live config
in-process and require readiness before touching the unit:

```python
cfg = load(require_ready=True, require_discord_token=False)   # the LIVE config
assert cfg.agent.model == NEW_MODEL
assert all(m in cfg.provider.allowed_model_ids for m in [NEW_MODEL, FALLBACK_MODEL])
assert len(cfg.provider.api_key_entries()) >= 1
```

**Post-flight.** `worker ready: … model=<id>` in `gateway.log` is the acceptance signal, but
old lines persist — take the newest match, or compare the log's mtime against the restart
time, or a stale line from the previous route reads as success. Then confirm real traffic:
run two questions through the pipeline and quote per-turn seconds against the pre-switch
numbers.

**Restore path.** Back up each touched file first (`nyx.yaml`, `bin/gateway.mjs`,
`nyx.service`) into a dated backup dir; a failed switch is `cp` back + `systemctl
reset-failed` + restart, and `reset-failed` is required or systemd keeps refusing the unit
after `Start request repeated too quickly`.

## 9. Adding a fallback on a DIFFERENT vendor (not just a different model)

A same-provider fallback only changes a model id. A CROSS-provider fallback changes the
endpoint, the credential and sometimes the message contract, so each of those is its own
failure mode. Work the list below in order; every item on it has silently produced a
"dead fallback" that looked like a provider problem.

### 9a. Resolve the real base URL from the provider, never from a marketing URL

Provider config in another tool (a Hermes `config.yaml` provider block) may record the
model's *landing page*, not its API base. Trust a probe over a config value. A wrong base
usually returns an HTML 404 rather than a JSON error, which is the tell.

```bash
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' -H "Authorization: Bearer $KEY" <base>/models
```

Hosts also serve one model per **path prefix**. `/celeris-1/v1` serves `celeris-1`;
`celeris-1-magnus` 404s there and lives at `/celeris-1-magnus/v1`. The 404 body enumerates
the available prefixes — read it instead of guessing, then confirm with
`GET <base>/models` returning exactly the id you intend to run.

### 9b. Prove the two properties a support bot needs BEFORE wiring it

Per-route capability, not per-vendor reputation:

1. **Tool calling.** Send one function schema and require
   `finish_reason == "tool_calls"` with a populated `tool_calls` array. A route that answers
   in prose while ignoring `tools` cannot serve this pipeline at all.
2. **The tool LOOP terminates.** Feed a synthetic tool result back and keep going: the route
   must stop asking and emit content within the configured `max_tool_rounds`. Measure total
   wall time across all rounds; a route that is fast per call but never terminates is a
   runaway, not a fast route.

Both are cheap (seconds) and both are decisive, so run them before touching `/opt/nyx`.
`reasoning_tokens` in `completion_tokens_details` is normal on these routes and is not an
error — but it does mean the `max_output_tokens` trap from the diffusion section applies.

### 9c. A fallback's OWN credential — the documented field that is never read

The spec is `model|api_mode|base_url|key_env`. Field 4 is the credential env-var NAME, and
it is easy to find a build that parses fields 1-3 and **never reads field 4**: every
fallback then resolves keys through the PRIMARY provider block, so a cross-vendor fallback
sends the primary's key to the fallback's endpoint. That fails as a 401/403 and reads as a
dead fallback rather than a wiring bug.

```bash
grep -rn "parts.get(3)" crates/ --include=*.rs      # empty output == the field is ignored
```

Wire it so that (a) a named env var is used **exclusively** — never merged with the
primary's list, or a missing fallback key silently borrows a working wrong-vendor key;
(b) the fallback's key-pool state file is slugged from ITS env-var names, so two vendors
cannot overwrite each other's retirement state; and (c) a named-but-unset key yields ZERO
usable keys and the link reports it, so the failure is legible.

Gate it with a test that asserts the resolved env-var NAMES per link — the client already
exposes them, so no network call is needed:

```rust
let chain = LlmChain::build(&a, &p).expect("chain");
assert_eq!(chain.links[1].client.key_env_names(), vec!["FALLBACK_KEY".to_string()]);
assert_eq!(chain.links[0].client.key_env_names(), vec!["PRIMARY_KEY".to_string()]);
```

Write it RED first by forcing the field back to `None`; the failure message names the bug
directly (`a cross-provider fallback must use ITS OWN key env`).

### 9d. Hosts that reject a non-leading `system` message

Some OpenAI-compatible hosts enforce system-first strictly and answer a later `system`
message with `400 System message must be at the beginning.` This pipeline deliberately
places grounding evidence and the per-turn research directive IMMEDIATELY before the user
turn, which is a `system` role after history — so such a host 400s on the FIRST real turn
while every hand-written probe passes.

Do not restructure the layout globally. Add a per-route config flag, default `false` so the
current layout stays byte-identical, that folds those notes into the user content in the
same order:

```rust
let user_content = if deferred_system.is_empty() {
    model_text.to_string()
} else {
    format!("{}\n\n{}", deferred_system.join("\n\n"), model_text)
};
```

Adjacency is the property the layout exists for, and it survives the fold. Pin BOTH layouts
with a test that captures the real request body and asserts the role sequence: default
keeps a trailing `system`, compatible mode permits **exactly one** `system` (the persona)
and requires the question to still appear in the user content. The RED state is legible —
`assertion failed: exactly one system message ... ["system", "system", "user"]`.

### 9e. Prove the fallback SERVES, not that it is configured

A chain that builds correctly proves nothing about failover. Force the failover: point the
primary's `base_url` at a closed port (`http://127.0.0.1:9/v1`) and send a real turn. Expect
the primary's transport error in the log and then an `ok` turn served by the fallback link —
only the fallback could have answered. Quote that pair as the acceptance evidence.

Do **not** use `fallback_models: []` isolation for this test; the empty chain is what §3 uses
to measure a route honestly, and it removes the very behaviour you are trying to verify.

### 9f. Deploying it means restarting BOTH units

`nyx.service` and `nyx-control.service` each hold their own copy of the binary in memory, so
`systemctl restart nyx` alone leaves the other unit on the OLD image while `is-active` reports
`active`. Two different ports means two different turn logs, so testing the stale unit also
looks like "telemetry is broken". Mechanism, the process-age check and the post-deploy
acceptance rule: `rust-engine-operations.md` → "Two service units, one binary".

Accept on the newest `worker ready: … chain=[…]` line listing every link you intended — that
one line is what proves a multi-link chain actually built.

### 9g. Running a candidate on a spare port, and where to stage it

Run the candidate's `control` subcommand on an unused loopback port with its own
`NYX_TURN_LOG`, so the live service, log and ports stay untouched. Launch it detached with
`systemd-run` and poll for the listener:

```bash
systemd-run --unit=nyx-cand --collect \
  --setenv=NYX_WIKI_PATH=/opt/veltsupport/wiki \
  --setenv=NYX_TURN_LOG=/root/nyx-cand/turns.jsonl \
  --setenv=NYX_TURN_SOURCE=candidate \
  --property=EnvironmentFile=/etc/nyx.env \
  --property=EnvironmentFile=/etc/nyx-pg.env \
  --property=EnvironmentFile=/etc/nyx-control.env \
  /root/nyx-cand/nyx-cand control --config /root/nyx-cand/test.yaml --addr 127.0.0.1:3193
ss -ltnp | grep 3193
```

`control` exits immediately with only `NYX_CONTROL_KEY is not set` if you forget
`/etc/nyx-control.env` — a silent start failure that reads as a crash. Launching a daemon
with a plain `ssh '... &'` does not survive the ssh session; use `systemd-run` (or the
tracked background runner), never a shell `&`.

**Stage candidate binaries under `/root`, not `/tmp`.** `/tmp` on this host is a small
tmpfs that other sessions fill with migration dumps, and `scp` fails with a bare
`write remote ...: Failure` that reads as a permissions problem. Check `df -h /tmp` before
concluding anything, keep your own staging under `/root/nyx-cand/`, and remove only your own
files — other sessions' artifacts are not yours to delete.

### 9h. Kill by exact PID, never by pattern

A pattern kill for a common build command takes out sibling worktrees that another session
is building in the same workspace root. Resolve the PID from the listener or the unit and
kill that:

```bash
P=$(ss -ltnp | grep ':3193' | grep -oE 'pid=[0-9]+' | cut -d= -f2); kill "$P"
```
