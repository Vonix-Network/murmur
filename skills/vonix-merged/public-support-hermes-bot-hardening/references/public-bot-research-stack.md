# Public support bot research stack (industry-grade)

Verified on VeltSupport 2026-07-09.

## Why not interactive browser for public support

`browser_navigate` (agent-browser + Browser Use CDP) hit:

```text
Fatal javascript OOM in MemoryChunk allocation failed during deserialization
```

Root cause class: local **agent-browser (Node)** OOMs while deserializing CDP state
from a cloud Browser Use session — even when host RAM is fine and a CDP URL is
created successfully. Public bot cgroup (`MemoryMax≈1.5G`) makes local Chromium
sidecars worse. Interactive browser is also a larger attack surface (SSRF,
session cookies, heavy pages).

Industry pattern for community support bots (Fin/Ada-class): **curated KB +
HTTP search/scrape**, not full browser automation for every doc lookup.

## Canonical ladder (load-bearing)

| Tier | Tools | When |
|------|--------|------|
| 1 | `vonix_*` (FAQ, wiki, items, recipes, where_find, mods, servers) | Always first for Vonix facts |
| 2 | `web_search` → `web_extract` (Firecrawl via Nous gateway) | Empty/shallow vonix, or user pastes a public URL |
| 3 | Interactive browser | **Off** by default on public bots until CDP client is proven stable |

## Required config (VeltSupport reference)

```yaml
toolsets:
  - web                    # only — do NOT enable browser for public support
agent:
  disabled_toolsets:
    - browser              # belt-and-suspenders with toolsets
    # ... other dangerous toolsets ...
  task_completion_guidance: false
  parallel_tool_call_guidance: false
web:
  backend: firecrawl
  use_gateway: true
browser:
  # kept for future re-enable only — not loaded while toolsets omits browser
  cloud_provider: browser-use
  use_gateway: true
  inactivity_timeout: 90
trust_gate_public:
  allowed_tools:
    # web_search, web_extract, all vonix_* — NO browser_* entries
```

SOUL `<tool_grounding>` must spell the ladder and say browser automation is
disabled. Zero-occurrence rule for framework name tokens still applies.

## Verify

- `bin/_verify.py`: all `browser_*` **blocked**; `web_search`/`web_extract`/`vonix_*` **allowed**
- Smoke: Firecrawl extract `https://example.com` returns Example Domain
- Smoke: `web_search` returns public hits
- `hermes status` under `HERMES_HOME`: Web tools active via Nous subscription
- Logs must **not** show agent-browser JS OOM after disable

## When to enable the staged read-only browser lane (optional)

A stable local browser can be enabled without opening interactive mutation. Require all of these:

1. `agent-browser` and Chromium installed for the service user in a service-owned runtime home (not a root-only cache or flaky bare `npx` path)
2. The service bootstrap exports `HOME` and `AGENT_BROWSER_EXECUTABLE_PATH` so the running unit resolves the same browser binary
3. Capability checks pass under the service account, not only the operator account
4. A real tiny public-page navigation plus snapshot succeeds after restart
5. Trust-gate blocks click/type/press/console/CDP/dialog/upload/delegation; allow only navigate/snapshot/back/scroll/image extraction/vision
6. SOUL still prefers `web_extract` for static docs; browser remains a last resort
7. Verification matrix expects read-only browser tools to pass and interactive mutation to block

Until then, keep browser out of `toolsets` and `allowed_tools`. A browser enablement is not complete until live service env, post-restart runtime, and an actual navigation/snapshot are read back.
