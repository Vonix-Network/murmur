# Provider Availability Audit

Use this reference when a provider/model topology changes, an owner reports a new route, or the owner asks which provider sells a named model cheapest.

## Audit rule

Treat three states separately:

- Configured: the exact model identifier appears in the provider's live model inventory.
- Active: the current profile/session is using that provider and model.
- Approved: the risk and data-class policy permits that route.

A model being configured or active never grants effect authority, sensitive-data eligibility, or verifier independence.

## Safe audit pattern

1. Run `hermes profile list` and record the active profile/model without credentials.
2. Parse the profile `config.yaml` (or `~/.hermes/config.yaml`) structurally and print only provider names, `api`/`base_url`, `api_mode`, and `default_model` — never the `api_key` lines.
3. Enumerate each configured provider's own `/models` with its own key and grep the target model.
4. If the report and live inventory disagree, report the mismatch and retain the safer established route; do not silently patch policy or persist an unverified claim.
5. Routera is excluded for this owner: record its inventory as historical information only and never re-point work onto it as an elevated route.

Never print API keys, tokens, complete credential-bearing provider blocks, or secret-bearing URLs. When printing auth headers for evidence, mask to the first 6 characters.

## Cross-provider price sweep for one model

Goal: name the cheapest *reachable* host for one model id, and separate advertised from verified.

1. **One keyless index first.** `https://models.dev/api.json` is a single JSON of `provider -> models -> cost{input,output,cache_read}`. Filter for the model family and print cost per provider; the `api` field of each provider entry gives the base URL to probe. This finds hosts a single aggregator hides (a marketplace page showed one endpoint while this index carried twelve listings for the same model).
2. **Then the hosts' own catalogs**, which is what makes a price *verified*. Answer keyless (or with the configured key) at `GET <base>/v1/models` — pricing lives in `pricing`, `cost`, `input_price`, or `prompt_per_million` depending on vendor; normalize per-token fields by multiplying by 1e6 and never trust a pre-scaled display string.
3. **Aggregator endpoint tables** — OpenRouter `/api/v1/models/<author>/<slug>/endpoints` and Vercel AI Gateway `/v1/models` — carry per-endpoint pricing plus max-output and context. Useful, but they only list the endpoints that aggregator routes to.
4. **Convert non-USD platforms** through a live FX call (`https://api.frankfurter.app/latest?from=USD&to=CNY`) and show the rate used. A regional platform publishing CNY is often a few percent under the international USD list, not a discount worth switching for.
5. **Label every row**: `verified catalog` when the host's own inventory returned the rate, `advertised` for marketplace resale legs you cannot inspect, `list` for the vendor's own price. Never blend the buckets into one ranking.

### Interpreting what you find

- A listed id is not a payable rate. A price an order of magnitude under list, combined with `403 plan_required` / "free trial expired" on a real completion, is an expired entitlement or mis-scaled metadata — report the entitlement blocker, not the bargain.
- `401` on `/models` is a missing credential in this environment, not an absent route. Report "unverified: no key held" and keep the price as provisional.
- Distinguish `404 model_not_found`, `400 Invalid Model Name` (wrong namespace for that host), `503 No providers available`, and `403` — they mean different things and only the first two say anything about the id.
- Ads undercutting each other by 25-50% (`$0.40/$1.55` vs `$0.60/$2.325` vs list `$0.80/$3.10`) are almost always unverified resale legs. Say so; do not recommend them as the floor without the owner accepting the trust trade.

### Normalizing before naming a winner

Price a stated workload, not a sticker pair. For an always-reasoning or long-output model:

- split input into cached and uncached at a realistic hit rate and bill cache reads at the cache rate;
- count output at its reasoning-inflated size, since reasoning tokens bill as output — the model's default effort may be its maximum, so output dominates the bill and a host discounting only input is not meaningfully cheaper;
- express the result as cost per turn and per month at a stated turn count, and as a % against the vendor list price, so the comparison survives a changed workload.

Deliver the matrix as plain labeled lines (route, in/out/cache per 1M, % vs list) plus the workload line and one recommended next step — in Discord, no tables.

## Audit snapshot that motivated this rule

During a routing review, the running default profile was `gpt-5.6-luna`. The live inventory listed `gpt-5.6-luna` under `g0i`; `g0i` did not list Terra at that time. Routera listed `openai/gpt-5.6-luna` and `openai/gpt-5.6-terra`. The owner reported that both Luna and Terra had become available through G0I. Luna was therefore confirmed by live state, while G0I Terra remained unconfirmed. This snapshot is historical evidence for the discrepancy-handling procedure, not a permanent availability claim.
