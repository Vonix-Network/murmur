# Runtime tool and research-lane audit

Use this reference when Nyx/VeltSupport appears to have broken Minecraft or research tooling. It captures the reusable contract checks; observed host-specific values belong in the incident report, not here.

## Evidence matrix

| Layer | Read-only check | Failure meaning |
|---|---|---|
| Hermes config | `toolsets`, `agent.disabled_toolsets`, `web.backend`, `web.search_backend`, `web.extract_backend` | Capability may be disabled or explicitly pinned to an unavailable provider |
| Trust gate | effective `allowed_tools`; web/browser query filters | Schema visibility does not imply execution permission |
| Local plugin | registered tool names and count | Source presence does not prove runtime registration |
| MCP backend | registry/list endpoint and health | Service liveness does not prove tool availability |
| MCP flags | enabled master switch and per-tool flags | Registered tools may still be disabled |
| Wiki adapter | actual URL/path, token/config presence, process/socket state | A populated alternate wiki is not automatically wired |
| Wiki **prefetch** lane | `local corpus loaded pages=N` at boot; `reason` on a no-tool turn | Two wiki stores look identical to a tool count, but only one is read |
| Web backend | selected search and extract providers, independent availability | Generic readiness can disagree with the explicit backend |
| Browser lane | enabled toolset, trust-gate allowlist, provider readiness, bounded smoke test | Browser registration alone is not usable browser access |
| Functional gate | one bounded call per required lane | Structural checks cannot certify runtime research |

## Reusable procedure

1. Pin the live profile/home and inspect config structure without reading secret values. Record only credential key names and presence state.
2. Enumerate the local plugin registrations and compare them to the configured/allowlisted tool names.
3. Query the live MCP health endpoint and, if authorized credentials are already available to the process, use a bounded authenticated registry read. Never print HMAC or API-key values.
4. Read the backend registry source or a sanitized registry response. Mark every advertised-but-unregistered tool as contract drift.
5. Trace wiki tools to the actual adapter. Check the endpoint, service state, token/config presence, and one bounded search/get probe. Distinguish failure classes: missing adapter config, unreachable service, disabled backend, empty result, and stale alternate corpus.
6. Resolve web selection separately for search and extraction. Report configured, selected, available, and probed result. Do not infer fallback from the mere presence of another provider credential.
7. Keep browser navigation/read-only tools separate from browser mutation tools. If browser is needed, enable only the minimum read-only surface, run a bounded smoke test, and inspect resource behavior before expanding scope.
8. Require verification to include registry parity and functional probes. `service active`, `HTTP 200`, plugin discovery, and allowlist tests are necessary but insufficient.

## A retrieval lane that never appears as a tool call

An audit that only counts `tools[]` will miss a whole lane. Before the provider is
called, the engine prefetches documentation for question-like turns and injects it as a
hard-capped context block — **500 characters across at most 3 pages** — prefixed with
*"Answer only from these excerpts."* It is not a tool call and does not appear in the
turn log.

So when answering "why did the bot not know X":

- **A correct answer with `tools: []` is not evidence of no retrieval.** The prefetch runs
  invisibly; judge the lane by `reason`, the reply text, and answer latency.
- **Absence of a tool call is not absence of a knowledge lookup.** Check whether the turn
  abstained (`abstained:no_evidence`, `abstained:ambiguous`) before assuming a data gap.
- **The prefetch cap is far tighter than the search excerpt** (~166 chars per page vs 1,800),
  so "the page exists and search finds it" does not mean the cheap path can answer from it.
- The index is built **once at boot** from the configured wiki path. A page added to disk is
  invisible until **both** services restart; confirm with the boot line's page count.
- The file cap truncates **silently** by sorted path — count files on disk before concluding
  the loader dropped them.

Distinguish the stores too: the markdown tree serves `wiki_search`/`wiki_get` on the live
engine, while the article table is reachable only through the Python pipeline. Inserting
rows into the table does not make an article retrievable.

## Safe verification shape

```text
PASS only when:
  required tool name is registered at every layer;
  its backend flag is enabled;
  its selected dependency is available;
  one bounded real call returns a complete structured result;
  output remains within public-data and trust-gate scope.

BLOCKED when:
  any layer is missing, stale, mismatched, or unverifiable.
```

## Pitfalls

- Do not call a local wiki “live” because files exist; prove the retrieval path.
- Do not call web search healthy because a generic web readiness check is true; probe the explicitly selected backend.
- Do not silently switch an owner-facing provider or expose credentials to make a price/availability claim.
- Do not re-enable browser click/type/press merely because search or extraction is unavailable.
- Do not treat a structural verification suite as product acceptance.
