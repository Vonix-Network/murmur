---
name: llm-api-provider-verification
description: Verify if an LLM API endpoint/model is authentic or proxied, and price resellers.
license: MIT
author: Hermes Agent
version: 1.4.0
category: mlops
---

<!-- provenance: hermes-oro:mlops/llm-api-provider-verification sha256:3547d28e9bb3e916; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# LLM API Provider Verification

## When to Use

- "Is this endpoint really Claude/GPT X, or a cheaper model behind a compatible API?"
- "Is this model enabled for my account or region?"
- "Does this custom endpoint faithfully support the API surface my product needs?"
- "Which LLM API reseller is cheapest for model X, or across these vendors?" — the pricing
  track; procedure in `references/reseller-price-audit.md`.
- "Is this model actually caching my prompts, or is my metric just not wired?" — the
  cache-verification track; retention probe and field-namespace traps below.
- A configured route may be answering from a model nobody selected.

Do not use this skill to *buy or wire* a reseller into production — verification and pricing
produce findings; deployment and credential use are separate authority decisions.

## Core principle

Do not equate model fields, `/models` listings, self-identification, response IDs, API compatibility, or client construction with authenticity or entitlement. A proxy can spoof metadata, and a global catalog can list models unavailable to the current account. The deliverable is a confidence-bounded verdict across separate dimensions:

- **Transport reachability**: can the credentialed client reach the endpoint?
- **Account entitlement**: does the exact account/region report the exact model available?
- **Functional compatibility**: does the endpoint work with the expected client surface?
- **API fidelity**: does it enforce documented constraints?
- **Upstream authenticity**: can we prove or strongly infer the actual upstream model?

When certainty is impossible from black-box access, say so directly.

## Exact-model and marketplace discovery

- Search and report the exact model identifier, not merely the model family: a listing for `MiniMax`, `MiniMax-M3`, or `MiniMax-H3` is not evidence for `MiniMax-M4`.
- Keep provider classes separate in the result: direct official API, documented gateway, catalog-only discovery, and forum/vendor advertisement. Never merge a catalog row or seller claim into a verified entitlement result.
- For each candidate, capture the public source, advertised base URL or endpoint surface, exact model ID, protocol, region, price/tier claim, and verification status before ranking it.
- Rank exact-model matches first, then generic-family matches, and explicitly label missing model-version evidence instead of inferring the newest release.

## Secret hygiene

- Never print or echo user-provided API keys.
- If a key fingerprint is useful, print only a short hash prefix.
- Do not persist keys in skill files, logs, templates, or scripts.
- Probe scripts must read secrets from environment variables or protected local files, not hardcode them.
- Persist only redacted status, public model IDs, HTTP classes, endpoint host/path, and timestamps.

## Verification workflow

1. **Discover endpoint surfaces**
   - For OpenAI-compatible APIs, test the documented `/models` surface and the required request surfaces separately.
   - For Anthropic-compatible APIs, test the documented `/messages` surface and required headers.
   - Try only provider-required auth headers; never print them.

2. **Separate catalog from entitlement**
   - Treat global `/models` presence as catalog evidence only.
   - **A `/models` 200 is not credential evidence either.** Some providers answer the catalog route with no key at all, and with a deliberately wrong key, so the same 200 arrives for a valid credential, an expired one and a string of garbage. Establish that first with two free probes — request it with no `Authorization` header, then with `Bearer sk-totally-invalid` — before treating any catalog response as evidence. Only the authenticated surface (`/chat/completions`, `/messages`) proves a credential, and only that surface may be cited as "the key works".
   - Query an exact account-scoped model record or provider-equivalent availability endpoint when available.
   - Record account/region-scoped `available`/`unavailable` status and redacted reason.
   - An exact model-specific HTTP 401 saying the model is unavailable for the account is an entitlement/access blocker, not proof of a local selector typo.

3. **Probe the required API surface directly**
   - Send a minimal benign request with bounded output on the surface the owner requires.
   - If `/responses` is required, test `/responses`; test `/chat/completions` only as a separate control.
   - Never silently downgrade the required wire surface because another surface failed.
   - An error saying a model does not support one surface is surface-capability evidence only; it does not prove the other surface works.
   - Use a known available control model, if permitted, to distinguish endpoint/auth/region health from target-model entitlement.

4. **Correlate fresh runtime lineage**
   - Verify logs show the exact provider, base URL, model ID, API mode, and request session.
   - Configuration is intent, not route-health evidence.
   - Fallback activation is not fallback health and does not prove that the primary model was replaced.

5. **Run basic compatibility probes**
   - Exact string output.
   - Streaming smoke test.
   - Tool-call/function-call schema.
   - JSON/structured output behavior if claimed.
   - Small reasoning/math checks, but do not over-weight one-off failures.

6. **Probe API fidelity against official docs**
   - Load official provider docs for the exact claimed model.
   - Test documented breaking changes and unsupported parameters.
   - Compare error codes, required headers, response shapes, usage accounting, and streaming events.

7. **Detect proxy/wrapper fingerprints**
   Red flags include provider-version headers ignored, mixed response shapes, router/account wording, identical behavior across models, suspicious aliases, and placeholder lifecycle metadata.

8. **Report in two dimensions plus route status**
   Keep the final concise:
   - `Transport: PASS/FAIL`
   - `Account entitlement: PASS/FAIL/UNPROVEN`
   - `Required API surface: PASS/FAIL/MIXED`
   - `Functional compatibility: PASS/FAIL/MIXED`
   - `Authenticity: PASS/FAIL/UNPROVEN`
   - Evidence bullets and owner action, without secrets.

## Bedrock Mantle interpretation

For Mantle-style OpenAI-compatible endpoints:

- `/v1/models` may return HTTP 200 while `/v1/models/{exact-id}` reports `status: unavailable` with an account-specific reason.
- A model can appear in the global catalog and still be unavailable to the current AWS account or region.
- A model-specific HTTP 401 stating it is not available for this account is decisive entitlement evidence.
- HTTP 400 stating a model does not support `/v1/responses` or `/v1/chat/completions` is surface-capability evidence. It does not prove the other surface is valid.
- A control model succeeding on one surface proves only that the endpoint and credential path work for that control model.
- Do not infer support from cached model metadata, friendly names, general provider catalogs, or an OpenAI-compatible client constructor.

Detailed reusable procedure: `references/account-scoped-entitlement-probes.md`.

## Wiring a provider route into a product

Verification and wiring share one failure mode: a deployment answering from a model
nobody selected, which looks like it works.

- **`base_url` must not include the surface path.** An OpenAI-compatible client
  appends `/chat/completions` itself, so a preset ending in it produces
  `…/chat/completions/chat/completions` and a 404 that reads like a dead provider.
  Presets end at `/v1` (or the vendor's equivalent prefix).
- **A named preset exists so nobody hand-assembles three variables.** One selector
  (`inception` → base URL, model id, credential *variable name*) with explicit
  overrides still winning keeps both the shortcut and the escape hatch. Presets carry
  variable names, never values.
- **Refuse an unknown selector at startup.** Falling through to a built-in local
  endpoint means the product answers from a model the operator never chose — worse
  than refusing, because it appears healthy. Name the known values in the error.
- **Resolve the credential per call, not at construction,** if the key is ever set
  from the UI; a key captured into a struct at startup cannot be applied live.

### Moving the PRIMARY to a different vendor is not a one-field edit

Changing `model` + `base_url` leaves every other setting tuned for the OLD vendor, and each
mismatch fails independently — so the first fix reveals the second. Measured shape: a primary
switch produced three consecutive total outages, each a separate rejection, none visible to a
test suite because they are routing facts rather than code.

Enumerate and re-check ALL of these before declaring the new primary live:

- **The parameter vocabulary.** Vendors accept different enum sets for the same field. A
  `reasoning_effort: high` valid on the old route returned `400 Unexpected reasoning effort`
  because the new one accepted only `xhigh|medium|low` — and the provider's error message names
  its accepted values, so read it rather than guessing.
- **The key pool.** A pool listing keys for the OLD vendor's host will 401 them against the new
  host, retire each as invalid, and exhaust the pool before any model call. A pool must contain
  only keys valid for the endpoint it is used with. Symptom is every turn failing in
  milliseconds with no model call at all — zero rounds.
- **Message-shape rules.** Some vendors reject a `system` message that is not leading
  (`400 System message must be at beginning`). A product that injects grounding/context
  immediately before the user turn satisfies that rule on one vendor and violates it on
  another.
- **Capability gaps that only appear on a specific input.** A model can be fine for chat and
  still refuse images (`400 Image inputs are not supported for this model`). Check the actual
  input classes the product sends, not just a text prompt.

**Verify with one real turn of each input class after the switch** — plain text, a tool-calling
question, and any media the product accepts. A readiness check that only validates config
parsing and route construction says nothing about whether a turn completes. When several faults
stack, expect the failure mode to CHANGE after each fix (400 → 401 → 400 with a new message) and
keep reading the provider's own error text until turns succeed.

**A 4xx is not retryable, so a capability mismatch STOPS the chain instead of falling through.**
If the primary cannot serve an input class, a request carrying that input fails on the first
link — the fallbacks that could have answered are never tried. Route by capability when the
product sends mixed inputs, or state plainly that the class is unsupported on that route.

## Pricing a reseller before recommending it

Authenticity and price are separate questions and a router can fail either one. A vendor can
be genuinely serving the model and still be the wrong buy, and the reverse.

- **Never compare base rates.** A `$0.10/1M` headline with a ×8 per-model multiplier is
  `$0.80/1M` on the model the owner actually wants. Compute the effective rate for every
  model before any cross-vendor comparison.
- **Pull cache-read and cache-write into the matrix, not just input/output.** A flat-rate vendor
  charges full input on tokens a caching rival bills at 5-10%; ranking on in/out alone picks the
  wrong winner. Report the share of rows offering no cache at all.
- **Prefer the vendor's own machine-readable catalogue over marketing HTML.** Probe
  `/models.json`, `/api/models`, `/v1/models`, `/api/pricing`, `llms.txt` on the vendor host;
  most expose full per-model input/output/cache rates, and a marketplace route can expose
  every competing offer at once. This is faster and far more accurate than reading pricing pages.
- **Report cheapest input and cheapest output separately.** The same vendor rarely wins both,
  and collapsing them into one number hides the split.
- **Flag models priced above official list.** Vendors that publish their own negative savings
  are demonstrating the header discount does not hold across the catalogue.
- **Name the tier behind any deep discount.** A Claude model at 94-97% below list is almost
  always IDE-assistant quota (`kiro`-style) scraped into a relay, not the Anthropic API. Never
  quote such a price as "the API at $X" — say what the mechanism is and what it cannot promise.
  Tiers, group-name markers and the reliability spread: `references/grey-market-price-tiers.md`.
- **Attribute uptime to the group, not the vendor.** One provider routinely shows ~99% on its
  `stable`/`max` group and 0-51% on its cheap group. A vendor-level uptime badge beside a cheap
  price is measuring a different group than the one being quoted.
- **A published catalogue is not a verified service.** State the verification gap: rates read,
  nothing purchased, no key minted, no latency or model-identity benchmark. Resold credentials
  carry no SLA, are revocable at will, and carry model-identity variance.

Full sweep-to-ranking procedure — aggregator marketplaces, forum pagination, catalogue endpoint
probing, currency/ratio normalization, OCR of image-only rate cards, ranking:
`references/reseller-price-audit.md`.

## Verifying prompt-cache claims

"The cache is broken" and "this provider does not cache" are different findings, and a
third — "nobody reports it" — is the one that costs the most. Separate them with two
probes before touching any prompt.

**A zero means nothing until you prove the counter can be non-zero.** Check that the
metric is wired end to end first: a field missing from the response-parsing layer, or a
hardcoded `0` in the place that writes the log, is indistinguishable from a provider with
no cache. Read the counter's assignment sites, not just its type.

**The retention probe: send one body N times, byte-identical.**

```python
body = json.dumps({"model": M, "max_tokens": CAP, "temperature": 0.6,
                   "messages": [{"role": "system", "content": PREFIX},
                                {"role": "user", "content": Q}]}).encode()
for _ in range(6):        # SAME bytes every time
    ...  # record prompt_tokens_details.cached_tokens + cache_read_input_tokens
```

Read the sequence, not the total: a cached count that MOVES on identical input is the
provider (backend rotation or cache expiry), and no prompt change can fix it. Measured on
three routes, same prefix, six identical calls each: one reported nothing at all, one
`0,1792,0,0,0,0`, one `0,1712,1725,1792,0,1730`. Only the third was useful, because its
non-zero rounds cached the whole prefix.

**Expect the cache fields to be double-namespaced and inconsistently present.** OpenAI-style
`prompt_tokens_details.cached_tokens` and Anthropic-style `cache_read_input_tokens` /
`cache_creation_input_tokens` can both appear on the SAME model, and the details block is
omitted entirely on some calls. Take `max()` of the two, and count an absent block as "not
reported" rather than `0` — summing top-level keys records zero hits for a working cache.

Two more traps: a small constant (e.g. `116` on a ~7k prompt, repeated across many calls) is
the cache FLOOR, not a hit — do not average it in as one. And **no provider here reports
cache WRITE**, so derive it as `input - cache read` and label it derived rather than citing
an always-zero `cache_creation_input_tokens` as proof nothing was written.

Do not judge a route on cache alone: the fastest-caching route can still lose on answer
quality or turnaround, and a diffusion-style model returns `content: null` at a small
`max_tokens` because the budget went to reasoning — raise the cap before concluding anything.

## Pitfalls

- Do not claim “fake” solely from a math miss.
- Do not claim “real” from self-ID or a global catalog listing.
- Do not treat a catalog 200 as proof a key works. Probe `/models` once with no key and once with a garbage key; if either returns 200, that endpoint carries no auth signal and a 401 from the chat surface is the real answer.
- Do not stop after OpenAI compatibility when the claim is Anthropic/Claude.
- Do not interpret fallback activation as primary success or fallback health.
- Do not suggest adding credits when the primary blocker is model entitlement.
- Do not silently switch the requested API surface.
- Do not make impossible claims without provider-side logs, signed attestations, or direct account evidence.
- Do not quote a reseller's base rate as its price; multiply by the per-model multiplier first.
- Do not publish a sub-$0.30 Claude quote without naming its tier — an IDE-quota relay price
  reported as an Anthropic API price is misleading even when the number is genuine.
- Do not assume what a `price_currency: CNY` row means. In one `new-api` feed the same label
  covers both ratio-of-official rows and raw USD-per-1M rows, and guessing wrong moves a price
  by the CNY rate (~7.6x). Calibrate against the vendor's own currency-labelled page before any
  row enters a USD table — see `references/reseller-price-audit.md` §5.
- Do not present a price audit as a quality or authenticity verdict — they are separate findings,
  and a cheap router is not thereby a good one.
- Do not conclude a cache is broken from a reported `0`, and do not quote a cache-hit percentage
  without saying which side measured it: our own counter and the provider's usage object are two
  different instruments, and a hardcoded counter reads a working cache as dead.

## Linked references

- `references/claude-sonnet-5-proxy-fingerprints.md` — condensed official-doc mismatch probes.
- `references/account-scoped-entitlement-probes.md` — account/region entitlement and required-surface probes for custom endpoints and Bedrock Mantle.
- `references/reseller-price-audit.md` — aggregator marketplaces and forum sweeps to a cheapest-per-model matrix: catalogue endpoint probing, currency/ratio normalization, OCR of image-only rate cards, ranking.
- `references/grey-market-price-tiers.md` — the price-tier model behind "95% off Claude": official vs wholesale vs IDE-quota vs implausible, group-name markers, and what each tier cannot promise.
- `references/per-surface-credential-mismatch.md` — the same model 401s in one surface (plugin, gateway, cron) but works in the CLI: resolve the per-profile `key_env` chain and probe each candidate key without printing secrets.
- `scripts/probe_llm_endpoint.py` — reusable no-secrets probe harness for OpenAI-compatible and Anthropic-compatible endpoint surfaces.
- `scripts/cache_retention_probe.py` — send one byte-identical body N times per route and classify the result as unreported / provider-oscillating / stable. Use it before changing a prompt to "fix" a cache hit rate.
