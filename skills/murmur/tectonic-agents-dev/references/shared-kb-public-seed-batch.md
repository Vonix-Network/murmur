# Shared KB public seed batch (class recipe)

Use when expanding Tectonic `kb_entries` / shared public knowledge for Minecraft ops/modding without claiming full pretrain or loading old-tenant brains.

## Decision (locked clearings)

| Role | Route | Notes |
|------|--------|------|
| Discovery draft (untrusted) | G0I / SuperGrok **Grok 4.5** | Breadth oversample ~2× target |
| Curator / candidate authority | Routera Codex **`openai/gpt-5.6-luna`** | Opens provenance; accept/rewrite/reject |
| Schema-only helper | Terra | After ceiling batch; not sole curator for first quality pin |
| Independent model-pick / sample verify | Sol read-only | Never authors + accepts same packet |
| DB APPLY | Owner-pinned only | Candidate ≠ promotion |

Sol hybrid pick (2026-07-23): Grok alone / Terra alone / Sol-as-author rejected for ceiling Batch-1.

## Batch-1 pin (worked)

- Target histogram: **16** `mod_meta`, **12** `crash_signature`, **12** `howto`, **8** `fact` (exactly **48**). No `skill` in Batch-1.
- Draft ≥90–100 → Luna filters to 48.
- Artifacts: `/root/DEV/tectonic-agents/.workflow/kb-seed-batch1/`
  - `GROK-DISCOVERY-DRAFT.json` (103, validate PASS)
  - `LUNA-CURATED-CANDIDATES.json` (48, SHA256 in `BATCH1-STATUS.json`)
  - `LUNA-CURATION-REPORT.md`, `validate_kb_seed_batch.py`
- Live counts may start thin post fresh-reset (~14 kb_entries / ~12 shared_skills from safe-export). Online public research is valid; full CF/Modrinth catalog pre-embed is **not** the design.

## Hard rules

1. Public HTTPS provenance only; scrub UUID/IP/email/`/opt/tecton/tenants` residue.
2. Kind enum matches promote path: `fact|crash_signature|howto|mod_meta` (+ `skill`→shared_skills later).
3. Cryash bodies: signature / causes / checks / safe remediation — no universal diagnosis.
4. Bound version-sensitive claims (MC + loader) when correctness depends on them.
5. Prefer first-party loader docs for normative claims; Modrinth project/version for mod_meta.
6. **Candidate-only** until owner APPLY + scrub/promote/dedup gates + optional Sol sample.
7. Never put old KEK dumps or migration secrets into model context.
8. Grok warm `--continue` for successor batches when same cwd/scope; fresh pin on goal change.

## Procedure

1. Pin goal N + kind histogram + exclude list (`skill` or not).
2. Write discovery brief → Grok CLI file-write draft JSON + SUMMARY.
3. Offline validate draft (`validate_kb_seed_batch.py`).
4. Luna brief: read draft only; rewrite accepted set; report reject themes.
5. Parent re-validate curated histogram + residue regex.
6. Optional Sol read-only sample (crash/howto + stratified mod_meta/fact).
7. Owner APPLY pin → promote path / curator adapter (not ad-hoc SQL from chat).
8. Record digest + status; next batch inherits palate not dirty overwrite.

## Honest product note

Tecton is **Minecraft-ops/modding domain**, not “fully pretrained”: tenant baselines are thin role skills; fleet smarts come from shared KB + overlay + online research at use time (`docs/shared-learning-layer.md`, researcher TRAINING).

## Failure modes

- Treating Grok draft as accepted knowledge.
- Promoting without opening cited URLs.
- Template-only systemd gates (unrelated but same verify-don't-trust class).
- Claiming old-server transfer supplied full training corpus after fresh-reset (it did not).
