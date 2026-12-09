# AB-SAMPLE — Phase 2 A/B record (SKILLS-MERGE BRIEF v0.1)

## Sampled clusters

OC2 (zeroclaw-simplify-review), OC5 (web-researcher), OC4 (git-assistant).

## Kimi K3.1 Pro leg

**UNAVAILABLE — no active Kimi route on this box.** `KIMI_API_KEY` is commented
out in the Hermes `.env` (legacy platform.moonshot.ai key), no Kimi model is
declared in any OMP provider, and the Hermes `kimi-coding` provider type has no
credential. The brief's decision rule ("If DeepSeek wins or ties, DeepSeek does
bulk; Kimi must beat it to displace it") therefore resolves to **DeepSeek does
bulk** by default. Recorded here per the evidence rule rather than silently
skipped.

## DeepSeek leg — results

### OC2 zeroclaw-simplify-review

- Route: `deploy/deepseek-ai/deepseek-v4.1-flash-1017` (the pinned 1017
  snapshot), thinking=high. One automatic stream-stall retry, then completed.
- Mechanical verbatim: **97.3%** (36/37 body lines verbatim; 1 seam).
- Output: frontmatter contract conformant, `name: zeroclaw-simplify-review`
  matches the approved map, provenance comment present.

### OC5 web-researcher

- Route: pinned 1017 snapshot, thinking=high. Completed without retries.
- Mechanical verbatim: **100.0%** (33/33 lines; 0 seams).
- Output: contract conformant, `name: web-researcher`, provenance present.

### OC4 git-assistant

- First attempt on the pinned 1017 snapshot entered repeated stream-stall
  retries ("thinking loop detected") — concurrently the deploy.com organization
  was PAUSED (billing) and the chat endpoint answered HTTP 405 "organization
  paused". The stuck run was abandoned (output discarded).
- Re-run on the substitute carrier `g0i/deepseek-v4.1-flash` (route gate:
  provider=g0i, model=deepseek-v4.1-flash, ROUTE_OK) — see Phase 3 record for
  the outcome; if the large 4-source packet keeps stalling the merge is retried
  with thinking=low on the same route.

## Carrier change (recorded deviation)

Mid-run the deploy.com organization was paused (billing; HTTP 405 on chat,
200 on model listing). Effects:

- Phase 2 sample OC2/OC5 had already completed on the **pinned 1017 snapshot**
  before the pause; that evidence stands.
- Phase 3 bulk (OC4 redo + remaining 11 clusters) runs on
  **g0i/deepseek-v4.1-flash** — same model family and version line, different
  serving snapshot than the pinned `deepseek-v4.1-flash-1017`. Deviation
  recorded here; if Pargon restores the deploy account the bulk outputs can be
  re-run on the pinned snapshot for byte-level comparability.
- Deployment provider switched accordingly (`custom.g0i` in the deployment
  config; deploy.com pause documented in the guide's troubleshooting section).

## Scoring

Luna Phase 2 scoring verdict: see `docs/skills-merge/tools/` run logs and the
§8 completion report. Scoring criteria per brief §4 Phase 2: verbatim %,
factual drift, format fidelity.
