# Sourcing and Pricing a Grey-Market LLM API Reseller

Companion to the authenticity procedure in SKILL.md. That skill answers "is this endpoint
really the model it claims?" This file answers "what does it actually cost per model, and
which vendor is cheapest for my workload?" Both are needed before recommending a router;
neither substitutes for the other.

## 1. Sweep the marketplace listing category

MyBB forums (cracked.st, patched.to, most of this genre) paginate as `?page=N` on the
category URL. Get the page count from the pagination links, not by guessing:

```bash
curl -sSL -A "$UA" "https://<host>/Forum-services" -o s1.html
grep -oE 'Forum-services\?page=[0-9]+' s1.html | sort -u | sort -t= -k2 -n | tail -3
```

Fetch **sequentially** with a short sleep and a retry-on-thin-body loop. Parallel fetches
(`xargs -P`) trip nginx `429` within a dozen pages, and a 429 body is a few hundred bytes
of HTML, not a page — so validate by thread-link count, never by HTTP status alone:

```bash
for n in $(seq 1 $LAST); do
  for try in 1 2 3 4; do
    curl -sSL --max-time 45 -A "$UA" -o pg$n.html "$BASE?page=$n"
    c=$(grep -c 'href="[^"]*Thread-' pg$n.html)
    [ "$c" -ge 10 ] && break || sleep $((try*5))
  done
  sleep 1.2
done
```

Then dedupe across pages — the same sticky/important thread recurs on every page, so raw
link counts overstate the corpus by ~30%.

## 1b. Aggregate marketplaces beat forum sweeps for breadth

A forum sweep finds *advertised* vendors — a few dozen, ranked by who bumped their thread. When
the ask is "find me 100 providers" or "who is cheapest for this exact model", the aggregator
layer is the highest-leverage source and is far cheaper than more forum pages.

Probe these first, in this order:

```
https://subrouter.ai/api/pricing            # reseller book: every provider x every model
https://www.getcheapai.com/provider?all=1   # relay directory, hidden rows included
https://www.getcheapai.com/<model-slug>     # per-model cross-relay price ladder
https://openrouter.ai/api/v1/models         # reference: official list, no discount
prices.branolabs.com/api/prices.csv         # first-party/market list, citable baseline
```

Yields, to show why this replaces guesswork:

- `subrouter.ai/api/pricing` — 1.7 MB JSON, ~426 models x ~113 providers, with
  `provider_prices[]` carrying per-provider `input_price`/`output_price`, `price_currency`,
  `pricing_source` (`provider` vs `official`) and `group`. One request yields the whole market.
- `getcheapai.com/provider?all=1` — the default view hides most relays behind a JS toggle;
  the `?all=1` query returns the full directory server-side. A per-model slug page
  (`/claude-opus-5-5`) gives every relay's price ladder, entry cost, and — uniquely —
  **live API probe uptime per group**. Prefer this site's uptime numbers over vendor claims.
- `openrouter.ai/api/v1/models` — free, no key, official rates. Useful precisely because it is
  *not* discounted: it calibrates whether a quoted price is a real cut or the vendor inventing
  a fake list price to discount from.

Aggregators list Chinese-language `new-api` relays the English-language forums never carry, and
they carry per-group rows the vendor's own marketing page collapses into one headline.

## 2. Separate real vendors from resold-subscription stock

In a "Services" category the majority of listings sell *accounts* (ChatGPT Plus, Claude
Max, Gemini Pro, SuperGrok), not per-token API access. Two regexes do most of the triage:

```
api_ish  = (api|router|gateway|/1M|per million|llm|token pack|base url)
account  = (upgrade|accounts?|premium|subscription|login|invite)
```

Keep titles matching `api_ish` and not `account`. Then open the survivors — a title saying
`API` is often a captcha solver, SMS gateway, or checker API. Read the first post body.

Cross-post detection matters: the same vendors list on multiple forums. Two forums sharing
three vendors means the second forum's real marginal value is only its *new* names, and you
should say so rather than presenting a second full vendor table as new information.

## 3. Recover machine-readable catalogues (highest-value step)

Do not scrape marketing HTML for prices. Most of these sites expose the whole catalogue with
per-model rates. Probe these paths on each vendor host, in this order:

```
/models.json          /api/models           /v1/models
/api/pricing          /pricing.json         /llms.txt
```

Real yields seen in practice, to show why this is worth the probe:

- `/v1/models` — full model list *with* `pricing.price_usd_per_mtok` and a separate cache rate.
- `/api/pricing` — an entire offer book: every model, every competing seller offer per model,
  pre-computed `lowest_price`, `official_input_price`, `discount_percent`. Hundreds of KB.
- `/api/models` — a multiplier catalogue: base rate × per-model multiplier.
- `/models.json` — input, output, cached-input and cache-write prices per model.
- `/llms.txt` + `/llms-full.txt` — the vendor's own agent-facing catalogue summary.

Auth-gated siblings (`/api/v1/models`, `/api/models/<id>`) 401 while the public pricing route
stays open. Try a handful, then move on; do not burn the sweep on endpoint guessing.

**Next.js App Router sites** embed the catalogue in the flight payload instead. Unescape and
brace-match rather than regexing the minified JS:

```python
s = html.replace('\\"', '"').replace('\\\\', '\\')
i = s.find('"models":[{"id"')
start = s.index('[', i - 1)
# walk forward counting [ ] to find the matching close, then json.loads
```

Those payloads are often richer than the rendered page — e.g. both `list` and `billed`
pricing per model, which tells you the discount is a flat multiplier.

## 4. Image-only pricing: OCR it

The highest-discount vendors post their rate cards as images so they cannot be scraped.
`tesseract` reads them well enough to extract a rate table. Extract body images only —
signature/banner images are ads for *other* products and will OCR into nonsense that looks
like a price table if you grab every `<img>` on the page.

```bash
tesseract card.png - --psm 4     # psm 4 for tables, 6 for dense blocks
```

`--psm 4` handles the multi-column rate cards noticeably better than the default. Always
sanity-check an OCR'd number against the posted headline discount before trusting it.

## 5. Normalize before comparing — the actual analytic work

Three pricing shapes coexist and are not directly comparable:

| Shape | How to normalize |
|---|---|
| Flat (same rate in and out) | one number; state it is flat or a reader assumes two |
| Separate input/output | keep both columns; never average them into one headline |
| Multiplier × base | `rate = multiplier * base_rate`; compute it, don't quote the base |

A `$0.10/1M` base with a ×8 multiplier on the model you want is `$0.80/1M`. The headline base
rate is marketing; the multiplied rate is the price. Compute every cell.

Also normalize: per-million vs per-call, cache-read/cache-write as separate rates, and
"$X per $1 of official spend" bundle pricing (a different unit entirely — it cannot enter the
same per-million table; report it as its own billing mode).

### Cache rates are a fourth and fifth column, and they break flat-rate vendors

The aggregator feeds carry `cache_read_price`, `cache_creation_price` and
`cache_creation_price_1h` per provider row, not just input/output. Pull all of them into the
matrix — omitting them produces the wrong winner.

Two structural consequences worth stating in any report that includes cache:

- **A flat-rate vendor loses badly on cache.** Billing input and output at one number means it
  charges full input rate on tokens a caching competitor bills at 5-10% of input. On models with
  cheap input and expensive output, the flat vendor's single rate is also already the wrong shape.
  Comparing headline in/out alone hides this completely.
- **A vendor publishing no cache-write rate has no comparable cache economics.** Count rows where
  both cache columns are zero and report that share — a meaningful fraction of reseller rows
  (~a quarter in practice) offer no caching at all, and their low input price is not comparable
  to a caching vendor's.

Rank providers by cache-column coverage as well as price: a provider with cache rates on ~100%
of its catalogue is a different product from one with them on half, at the same headline price.

### Currency-column trap in Chinese `new-api` feeds

Aggregator JSON mixes `price_currency` values inside one table, and **the label does not tell you
what the number means.** In the same feed, some `CNY` rows are a *ratio of official price*
(a `model_ratio` against list price, which is how `new-api` works internally) while other `CNY`
rows are **plain USD per 1M with the wrong currency tag**. Guessing the transform wrong moves a
price by the CNY rate — ~7.6x — and silently inverts your ranking in the direction you are least
likely to notice: it makes cheap relays look expensive.

**The output:input ratio cannot disambiguate this.** Both transforms preserve the official
shaped ratio, because `ratio-of-official` maps `(i, o) -> (i*off_in, o*off_out)` and the raw
values already sit in official proportion. A row showing a clean 5:1 Claude ratio is consistent
with either reading, so do not use a ratio check as your evidence.

**Calibrate against the vendor's own currency-labelled page.** Open the vendor's model or
provider page, find a printed rate with an explicit symbol, and solve for the multiplier:

```python
mult = printed_value / raw_feed_value
# ~7.6  -> feed rows are USD, the CNY tag is cosmetic; use raw as-is
# ~1.0  -> feed rows are ratio-of-official; multiply by official list prices
```

```python
if mult > 5:            # cosmetic label
    usd_in, usd_out = raw_in, raw_out
else:                   # ratio-of-official
    usd_in, usd_out = official_in * raw_in, official_out * raw_out
```

Run it on **at least three models**. If one disagrees, the feed row and the page are describing
different *groups* — the feed keeps one row per provider per model, not per group. **The printed
page wins**; drop or re-derive the feed row rather than averaging the two.

Sanity gate every row before it enters the matrix: a resulting input under ~10% of official list
is the conventional "implausible" threshold that price aggregators themselves exclude from
"cheapest trusted" figures. Keep such rows, but mark them flagged and never headline them as the
cheapest available — the extreme rows are usually the ones with formula (`tiered_expr`) billing
or 0-50% measured uptime, and a formula-billed row has no posted rate to compare at all.

## 6. Rank and report

- Build a model × vendor matrix; report cheapest input and cheapest output separately,
  since the same vendor rarely wins both.
- Blended weighting (75% input / 25% output) approximates agent traffic and produces one
  defensible ranking. Recompute slot wins with the final matrix — do not carry forward counts
  from an intermediate pass.
- Name the count of slots covered (`wins 23 of 38 models`) so the reader knows coverage,
  not just the leader.
- Flag any model priced **above** official list. Vendors that publish their own negative
  savings are showing you the catalogue does not hold the header discount.

## 7. Risk framing that must accompany any such report

State plainly, every time:

- These are resold credentials obtained against the upstream provider's terms: no SLA, keys
  revocable at will, no processor recourse, model-identity variance.
- Published catalogue ≠ verified service. Say explicitly what was and was not done: rates
  read, nothing purchased, no key minted, no latency or identity benchmark. Label it a
  verification gap.
- Distinguish vendors that publish a status page, live catalogue, or refund path from those
  posting only images and a Telegram handle. Transparency is a real signal, though not proof.
- Never route owner credentials or protected data through any of them; that is a separate
  authority decision from the purchase.

## 8. Deliverable shape

Evidence-backed Markdown saved in-project and attached, not dumped into chat: headline,
method/scope (pages swept, threads parsed, what was excluded and why), cheapest-per-model
table, vendor summary, ranking, risk section, verification gap. Keep the chat reply to the
decision and the sharpest findings; the artifact carries the depth.
