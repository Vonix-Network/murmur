# Choosing and swapping the web search/extract backend

Use when a support or research agent's outbound web lane needs a provider decision
(new provider, provider change, "is X better than Y?"), or when the existing lane
produces weak sources.

## Never decide from published benchmarks alone

Every prominent comparison of these providers is written by a vendor: each
provider publishes a "vs" page or a benchmark blog, and a third-party vendor
publishes a third ordering. Measured across three such sources in one pass the
rankings contradicted each other on the same benchmarks. Treat them as marketing
inputs, not evidence. The decision belongs on the agent's OWN question set,
because a support bot's workload is unusual (long-tail community phrasing,
nicknames, misspellings) and no vendor benchmark covers it.

## Measure three axes, not one

Recall alone is the wrong gate — a provider can return five plausible links and
still be useless for answers.

1. **Latency per call.** Multiply by the calls ONE turn makes (measured: a single
   hard question issued 20-47 tool calls, of which 4-9 were web searches), then
   compare against the turn deadline. A ~0.6s/call saving is ~5s/turn at eight
   searches — real but rarely decision-grade on its own.
2. **Top-source class.** Grade the TOP hit by authority: official project page
   (CurseForge/Modrinth/GitHub) > project/community wiki > forum/Reddit > video >
   SEO farm/unknown. Measured baseline on 14 real questions: recall 14/14 while
   only 5 top hits were official-or-wiki, 4 were video and 5 were SEO/unknown.
   That gap — not recall — is the actual defect, and it is invisible in a hit-rate
   score. A support answer must be citable; a video and an SEO farm are not.
3. **Cost at the observed volume.** Both major providers are effectively free at
   a support bot's traffic (a monthly free credit allowance resetting each month
   vs a free tier of ~1000 credits/month with a few hundred used). Cost decides
   nothing here; do not let it drive the choice.

Report recall, top-source class distribution, and median/max latency per
provider on the same question list, and name which questions each provider found
that the other missed (“only provider A found: ...”) — a tie in totals can hide a
real per-question split.

Answer CORRECTNESS is not measurable this way; it needs the model. Run the live
scored eval once per backend for the end-to-end number, and say plainly that the
source-quality run is a proxy.

## Ship it behind a flag, never as a straight swap

Write BOTH adapters and select with one env value (`WEB_BACKEND=tavily|exa`).
Rationale: the swap and the rollback are each one line plus a restart, the old
provider stays available as a fallback, and the bake-off can run both against the
same questions in one process.

- **Normalise at the adapter boundary.** The providers are NOT interchangeable
  shapes: one takes the key in the JSON body and returns `results[].content`;
  the other takes it in an `x-api-key` header and returns `results[].highlights`
  plus `results[].text`. Emit ONE result shape from both so the model, the trust
gate and every existing test keep working unchanged.
- **Request both snippet forms from a semantic provider** (highlights for the
  snippet, full text as fallback). A short highlight can omit the concrete detail
  a support answer needs (a recipe, a version, a number); a full page costs
  context.
- **Fail CLOSED per backend.** Selecting a backend whose key is absent must error,
  not silently fall through to the other provider — a public bot must not answer
  from an unvetted source because a key is missing. Log the ACTIVE backend name at
  startup; a silent fallback is otherwise invisible.
- **Keep the SSRF guard ahead of the extract path for every provider.** A hosted
  extractor fetches server-side, so an internal URL is not fetched from your host if
  you forward it — but it still leaks internal
  hostnames to a third party. Validate before submitting, and assert that in tests
  for each backend, not just the original one.
- **Never let a key reach an error message.** Assert in tests that a transport
  failure's message contains the backend name and not the key.

## Verify the key before trusting the switch

Have the credential-install path self-validate with one real bounded call against
the selected backend. Prove the check is meaningful by running it once with a
deliberately invalid value and confirming it returns the provider's auth failure —
a check that passes with a bogus key is testing nothing. This catches the classic
mistake: a wrapper that forwards the variable by NAME from a shell whose
environment does not contain the new value, so the check silently tests an empty
key instead of the installed one. Source the env file inside the wrapper first.

## Provider-side facts worth knowing before wiring one up

- Extractors can bundle page text with the search call, which removes a
  round-trip; the other flavour needs a separate extract call. Prefer the bundled
  form when the model needs page bodies, since a separate call costs a whole tool
  round inside the turn budget.
- Per-URL failures are reported in a `statuses` array, not as an HTTP error.
  Surface only the failure TAG, not the provider's raw error body.
- A provider's `/usage`-style endpoint reports plan and credit counters but often
  no account identity — it cannot tell you whose account a legacy key belongs to.
  Do not promise to "rotate" a key when the account behind it is unidentifiable;
  the honest options are to leave it, replace the provider, or issue a fresh key
  on an account you control.
