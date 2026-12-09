# Shared learning layer + the Researcher platform agent

The platform-wide shared brain: one tenant-agnostic knowledge substrate that ALL
tenant agents read from and (via a scrubbed on-ramp) contribute to, plus the
PLATFORM agent that curates it. Load this when touching `0020_shared_kb.sql`,
`tenant-runtime/researcher/`, `docs/shared-learning-layer.md`,
`docs/researcher-agent.md`, or the `kb_promotion_queue` promote path.

## The three tables (migration 0020, two shapes)

- `kb_entries` — GLOBAL curated knowledge (no `tenant_id`, no RLS, `GRANT SELECT
  TO tecton_app`, curator-only writes). `kind IN
  ('fact','crash_signature','howto','mod_meta')`, `content_hash text UNIQUE` for
  dedup. Copies the `0014_model_prices` global-reference shape.
- `shared_skills` — GLOBAL versioned skills library (same global shape). `name
  UNIQUE`, `version int`, `industry_grade bool`. Seeded with the
  `industry-grade-completed-product` STANDING DIRECTIVE.
- `kb_promotion_queue` — TENANT-SCOPED RLS staging (copies `0013_artifacts`
  ENABLE+FORCE RLS + `tenant_isolation` on `app.current_tenant` + full CRUD
  grant). `payload jsonb` MAY contain tenant data; `scrubbed bool default false`;
  `status IN ('pending','scrubbed-review','promoted','rejected')`; `kind` adds
  `'skill'`. This is the ONE bridge from tenant scope to the global layer.

Privacy invariant (the whole reason for the split): raw tenant data lives ONLY
in the RLS-scoped queue; it reaches the global tables ONLY through an explicit
curator scrub step. Enforced three ways — structural (globals have no tenant_id
/ no RLS, queue is FORCE RLS), procedural (must be scrubbed before promote), and
least-privilege (only the BYPASSRLS curator writes globals + reads cross-tenant).

## The Researcher (PLATFORM agent, NOT one of the 4 tenant agents)

The 4 LOCKED tenant agents (Orchestrator, Server Manager, Support/RAG,
Moderation) run inside a customer's own Hermes runtime, are trust-toggled and
metered, and operate on THAT tenant's world. The Researcher is different:

| | 4 tenant agents | Researcher (platform) |
|---|---|---|
| runs in | customer `HERMES_HOME` + systemd | platform curator space + ephemeral scratch |
| identity | `tecton_app` (NOBYPASSRLS) | `tecton_admin` (BYPASSRLS) |
| trust/meter | trust-gate + tier, metered | none; not metered as agent actions |
| shared layer | SUBMIT candidates (RLS INSERT) | CONSUME + PROMOTE (scrub gate) |

So it belongs in AGENT-ARCHITECTURE's PLATFORM section next to Onboarding /
Billing / Tecton-support — never as an agent card, never in the AGENTS panel.
Its safety comes from structural boundaries, not a tenant switch: (1) read-only
PUBLIC sources (Modrinth API, jar metadata, crash corpora, docs/wikis); (2)
curator-write to global tables only; (3) the scrub gate on the queue; (4) scratch
purge (mktemp + `finally rmtree`, per the repo pattern in `stripe-e2e/lib.sh` /
`agent/bot.py` self-test) so no source blob or tenant text survives an ingest.

## The scrub/promote CORE (`tenant-runtime/researcher/promote.py`)

The migration only defines tables. The security-critical decision of what
crosses tenant→global is PURE Python, unit-tested with ZERO infra (no network,
no DB) — that is deliberate so the gate is fully testable.

- `scrub_payload(dict)->dict` — recursively generalizes every string leaf:
  uuid→`<uuid>`, IPv4/IPv6→`<ip>`, `/opt/tecton/tenants/<x>` path→`<tenant-path>`,
  email→`<email>`, and world/level/pack/server-name key VALUES→`<world>`.
  Deep-copies (never mutates input); preserves dict KEYS (schema) and non-string
  scalars (int/bool/None); recurses through nested dicts/lists.
- `content_hash(kind,title,body)->sha256 hex` — normalizes (NFC, lowercase,
  whitespace-collapse) then joins with a NUL delimiter so field boundaries can't
  collide (`("a","bc") != ("ab","c")`). Same logical knowledge → same hash → one
  row via `ON CONFLICT (content_hash) DO NOTHING`. This is the cross-tenant dedup.
- `detect_tenant_data(value)->list[str]` — the residue re-scan used by the gate.
- `promote_candidate(row)->PromotionResult` — the FAIL-CLOSED decision.

### FAIL-CLOSED is the durable lesson: never trust the `scrubbed` flag alone

`promote_candidate` REFUSES unless ALL hold:
1. `row` is a dict with an allowed `kind` and a dict `payload`.
2. `row['scrubbed'] is True` — the literal `True`. `1` / `"yes"` are rejected
   (defends against a sloppy set). A missing flag = not scrubbed = refused.
3. A FRESH `scrub_payload` + `detect_tenant_data` re-scan finds ZERO residue.
   This is defense in depth: even if `scrubbed=True`, a payload still carrying a
   uuid/ip/path/email is refused. The flag is an assertion, not proof.
4. The scrubbed payload yields a non-empty `(title, body)`.

On success it returns the SCRUBBED promotable `entry` + its `content_hash` for
the dedup INSERT. `kind='skill'` candidates target `shared_skills`, the rest
`kb_entries`; the same gate applies.

## Pitfalls proven this session

- **World/pack names arrive as a dict VALUE under a naming KEY** (e.g.
  `{"world_name": "BobsWorld"}`), not as inline `world_name: X` text. A regex over
  the string body misses them. Add KEY-aware redaction: normalize the key
  (strip `_`/`-`/space, lowercase) and if it's in the world-key set, generalize
  the whole string value to `<world>`. `scrub_payload` must delegate its
  TOP-LEVEL dict to the same key-aware walker, not a plain comprehension, or the
  outermost `world_name` slips through.
- **Version-string vs IP false positive:** a naive IPv4 regex eats mod versions
  like `1.20.1`. Validate each octet 0–255:
  `(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)`, word-boundaried. Apply the SAME
  validated pattern in the residue re-scan detectors.
- **Test the fail-closed path by simulating a broken scrubber.** `monkeypatch`
  `promote.scrub_payload` to a no-op passthrough, feed a payload that still
  contains a uuid, assert `promote_candidate(...).ok is False` and the reason
  names the residue. This proves the re-scan catches a scrubber bug — the whole
  point of defense in depth — without needing a real broken scrubber.

## Tests + verify

`tenant-runtime/tests/test_promote.py` (add `RUNTIME` to `sys.path`,
`from researcher import promote`). Prove: scrub strips every identifier class,
unscrubbed / non-`True`-flag rows refused, `content_hash` stable + normalizes
whitespace/case + diverges on real difference + collapses cross-tenant dupes,
still-dirty-after-scrub refused (monkeypatched no-op), disallowed kind + empty
content refused. Run: `cd tenant-runtime && python3 -m pytest tests/test_promote.py -q`,
then the full suite for regressions. The migration itself is parse-verified with
`pglast` offline (see the data-model note); the promote core needs no DB.

## Seeding a directive into every tenant = 3 coordinated edits (recap)

To make a standing rule apply to all agents at seed time AND via the shared
library: (1) `tenant-runtime/templates/SOUL.md`, (2) seed skill at
`tenant-runtime/templates/skills/<name>/SKILL.md`, (3) `provision.py`
`install_templates()` globs `TEMPLATES_DIR/'skills'/'*/SKILL.md'` and
`copy_if_missing`. Keep the canonical versioned copy in the `shared_skills`
table seed so DB and files stay in sync. `provision.py` is edited by sibling
subagents concurrently — RE-READ before patching, then `py_compile` + `pytest`.
