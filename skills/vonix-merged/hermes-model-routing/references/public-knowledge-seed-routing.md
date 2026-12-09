# Public knowledge-seed routing (shared KB / curricula)

Use when seeding or expanding **public, tenant-agnostic** knowledge (`kb_entries`, method skills), not one-off chat.

## Sol-assisted pick (Batch-1 proved)

| Role | Route | Notes |
|------|--------|------|
| Discovery oversample | G0I / SuperGrok **Grok 4.5** | Cheap breadth; **untrusted draft** only |
| Final curator / candidate packet | Routera (or approved) **Luna** `openai/gpt-5.6-luna` | Source alignment, version bounds, histogram |
| Schema-only normalize | **Terra** | Support guest, not ceiling author |
| Independent review | **Sol** read-only | Sample/crash materiality; drops; never author+approve |
| Apply to DB | Parent + promote gates | Not a model role |

Hybrid: ~2× draft → Luna accept/reject/rewrite → parent validate → optional Sol → APPLY via scrub/promote.

## Reject as sole owner for ceiling batches

- Grok alone (fluent ≠ verified provenance)
- Terra alone (narrow schema ≠ loaders/crash calculus)
- Sol as primary author (destroys independence)
- SuperGrok GrokBuild as curator (implementation worker, not KB curator)

## Gates (minimum)

- Exact JSON schema + kind histogram
- HTTPS provenance; material support (URL presence ≠ claim support)
- No tenant PII/paths; no secrets
- Crash records: signature / causes / checks / remediation separated
- Dedup + content_hash before insert
- `apply_with_drops` is a valid Sol verdict — drop weak entries rather than poison the KB

## Sensitivity

Stay **public-only**. Never route dumps of `/etc/tecton/control-plane.env`, tenant homes, or credential-bearing envs. G0I is fine for public drafts; elevated APPLY uses host side-channels that never print secret values.