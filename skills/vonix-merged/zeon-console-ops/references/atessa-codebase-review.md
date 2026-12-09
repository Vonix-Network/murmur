# Attesa external review dispatch (Terra UI / SOL full-codebase)

When the owner requests a review by an Attesa model — `gpt-6.1-terra` for UI-only, `gpt-6.1-sol` for the final full-codebase review (the owner's stated final-review default) — call the provider's OpenAI-compatible endpoint directly. Never route through Hermes lanes.

## Endpoint + auth

- Parse `~/.hermes/profiles/oro/config.yaml` for the `atessa_openai:` block: `api:` (base URL, e.g. `https://atessa.top/v1`), `api_key:`. Read both in the client; NEVER print or echo the key.
- `POST {base}/chat/completions`, `Authorization: Bearer <key>`, SSL verify off (self-signed host).
- Payload: `model`, `max_tokens` (~9000 UI review / ~12000 codebase), **`reasoning_effort: "low"`** — the owner is charged for reasoning tokens; low yields 0 reasoning tokens and `finish_reason: stop`.
- Timeout generously (UI ~1–2 min, codebase several minutes): run as a tracked background job (`timeout` > 600s auto-backgrounds with notify_on_complete; never re-run it).
- Save output to `~/.hermes/profiles/oro/cache/scratch/zeon-<scope>-review-<model>.md`; report elapsed, finish_reason, usage, saved path.

## Codebase-review corpus assembly (full-review case)

The full non-test source tree (~2.3MB in zeon-server alone) does not fit one prompt. Build a bounded corpus:

1. Prepend a DEPLOYED FACTS block: auth mode, write-gating, live provider route, test counts, prior review findings + how each was resolved — so the reviewer verifies claims against code instead of re-deriving deployment state.
2. Full text for critical small/medium files (auth, settings, custom_endpoints, lifecycle, voice_providers core modules, browser drivers bidi/cdp/browser).
3. Giant files (service.rs ~480KB): HEAD cap (~45KB) + route-table digest (regex over dispatch arms) + a targeted handler-arm list; mark every truncation `HEAD {n} bytes — truncated` so the reviewer knows the boundary.
4. The single-file HUD (zeon.html ~447KB): NEVER inline the whole file. Emit a function index (regex over `function NAME(`) + curated excerpts of critical subsystems (brace-count extraction) + the jsdom smoke tests as behavioral specs.
5. Cap the corpus ~800KB (~220k tokens); Attesa handled it at low reasoning; a `context length exceeded` error means trim giants further, not retry unchanged.

## Finding triage (post-review)

Disposition every finding against source before acting — the corpus is excerpted, so excerpt artifacts and deployment-state mismatches are false positives by design. Grep the LIVE asset/route table first (a 'non-async await' finding quoted an excerpt while the real asset declared `async function`; a Firefox event-phase claim was disproved by the dual-browser suites). Fix only code-confirmed items; record each non-issue WITH its proof (test count, exact line) in the handoff so the owner sees disposition, not just a list of fixes. Capability-negotiation fixes that fail closed can break the OTHER browser driver — the full dual-browser suite is the gate, not the default one.

## Output contract

Ask for a prioritized findings list (P0/P1/P2), each with file + approximate location, the concrete issue, why it matters in production, and a one-line fix. Explicitly instruct: cite the code, do not praise, do not invent issues, do not recommend removing functionality. Keep under ~500 lines.
