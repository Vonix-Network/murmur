# Cost-reduction candidate closure

**Provenance:** Hermes/Oro curation learning, August 31, 2026. This reference records a reusable closure pattern, not a live activation instruction.

## Why this exists

Prompt/tool cost work mixes static measurements, live configuration, credential safety, and acceptance authority. A candidate can be behaviorally sound but still fail review because its packet scope or identity is not exact. Treat packet correctness as an independent gate.

## Repaired-candidate pattern

The session produced three candidate lineages for the same bounded Discord toolset delta:

1. **r1 — rejected:** the candidate root included only the intended inputs conceptually, but the pin and preflight artifacts sat in the same root without being in the five-file manifest. The verifier correctly rejected the packet scope.
2. **r2 — rejected:** the root was cleaned, but the delta still named `r1` and the review brief did not state the digest procedure. The verifier correctly rejected identity/procedure inconsistency.
3. **r3 — accepted pre-apply:** a clean five-file root, consistent candidate identity, explicit digest procedure, fresh parent gates, and a fresh independent read-only verifier produced `ACCEPT` with 9/9 checks and zero findings.

The lesson is general: repair the packet, not just the prose. Preserve each rejected verdict, create a successor pin, regenerate dependent hashes/metrics, and dispatch a fresh verifier.

## Closure checklist

1. Freeze the candidate root and enumerate every regular file.
2. Decide whether control artifacts belong inside or outside the root; make the manifest match the actual root exactly.
3. Use one candidate ID everywhere: delta, review brief, parent gates, pin, verifier request, and verifier result.
4. State the digest algorithm and canonical serialization in the review brief and pin.
5. Recompute all file hashes and the candidate digest after the last edit.
6. Run parent-owned deterministic checks.
7. Dispatch one independent read-only verifier against the exact pin.
8. Read the durable verdict artifact and verify its candidate ID, verdict, checks, findings, unavailable list, mutations, and effects.
9. Record Hermes acceptance separately from owner effect authority.
10. Treat every later edit as a successor requiring fresh gates and fresh review.

## Credential-safe rotation preflight

After a credential exposure or owner-reported rotation:

- Stop reproducing, copying, or using the value. Preserve only the redacted incident class and path.
- Verify only metadata: the old value is absent from the inspected live configuration, the resolved environment file exists, ownership/mode are appropriate, and the expected key is present without printing its value.
- Validate the path Hermes actually resolves instead of assuming the path named by a message. A path mismatch is an explicit report/owner action, not permission to copy or relocate credentials.
- Do not include credential values, derived values, raw config dumps, environment output, or secret-bearing URLs in candidate packets, verifier prompts, logs, or skill references.

## Attribute every saving to its layer before claiming it

Three budgets exist and they are not interchangeable. Name the layer in the claim:

| Layer | What is in it | Resident? | Cache-write sensitive |
|---|---|---|---|
| Index | skill names, truncated descriptions, and the FULL text of each indexed category blurb | yes, always | yes |
| On-load | a `SKILL.md` body, fetched via `skill_view` | only when loaded | no |
| On-demand | `references/`, `templates/`, `scripts/` | only when fetched | no |

The trap: moving a fat `SKILL.md` section into `references/` is a large, real, and easily
measured byte reduction that changes the index by **zero**, because that text was never
resident. Report it as storage/on-load hygiene, never as a token or cost saving.

The layers that actually pay are the `<available_skills>` block and the
`category_descriptions` map. Two consequences a skill-only scan misses:

- A `SKILL.md` `description` that already fits the 60-char render limit saves nothing when
  shortened; the renderer already truncated it. Only text that survives truncation counts.
- A `DESCRIPTION.md` frontmatter `description` is injected in FULL and is NOT truncated, so
  an over-long category blurb is a live index cost. Read the real map from
  `.skills_prompt_snapshot.json` under `category_descriptions` and sum it — do not infer it
  from `skills_breakdown`, which lists skills only and omits category entries entirely.

```python
import json
d = json.load(open('/home/pargon/.hermes/.skills_prompt_snapshot.json'))
cd = d['category_descriptions']          # full, untruncated, injected every turn
print(sum(len(v) for v in cd.values()))  # true index cost of category blurbs
```

`hermes prompt-size` reports `skills_index.chars` LARGER than the sum of the per-skill
index lines; that gap is the category blurbs plus markup. Account for it rather than
treating the per-skill sum as the whole index.

## Measurement boundary

`hermes prompt-size --platform <platform> --json` and tool-schema simulations measure assembled prompt/schema exposure. They do **not** prove provider billing savings, cache savings, latency, or quality improvement. Report static reductions as proxies and require independent runtime/provider accounting for causal cost claims.

For a Discord-only trim, verify the exact retained and removed toolset sets, prove other platform toolsets are unchanged, and preserve a bounded rollback to the prior list. Keep cold-memory/provider activation separate if it would add tools or schema before reducing hot context.

## Authority boundary

A verifier `ACCEPT` means the candidate satisfies its review contract. It does not authorize live configuration, gateway restart, plugin/provider activation, publication, messaging, credential changes, or production effects. Record `ACCEPTED_PRE_APPLY` until the owner authorizes the exact effect and a separate effect/read-back gate completes.
