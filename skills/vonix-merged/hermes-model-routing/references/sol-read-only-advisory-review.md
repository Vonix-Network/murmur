# Exact Sol read-only advisory/review route

Use this reference when the owner requires an exact Sol review through the approved Codex/Routera lane. It covers advisory reviews as well as candidate-pinned verification; an advisory is never acceptance or effect authority.

## Route identity

- Exact model: `openai/gpt-5.6-sol`.
- Canonical explicit Codex provider selector: `routera_codex`. A bare `-c model_provider=routera` is not a substitute for that explicit selector. The approved default-route recovery is different: omit `model_provider` entirely and treat the actual Codex transcript header as the route identity.
- Prove the route with a bounded, non-sensitive probe before launching a substantive review. Record the CLI header’s model and provider, complete output, exit status, and durable output path.
- Use `codex exec` with `-s read-only`, `--skip-git-repo-check`, an isolated or explicitly pinned working directory, and `-o <output-last-message-file>`. Feed long prompts from a file/stdin rather than embedding a fragile shell-quoted command.

## Evidence packet for large reviews

When the reviewer needs a live public site or a large repository, capture a bounded packet first instead of asking the reviewer to infer current state:

1. Pin the source URL/repository, timestamp, route list, commit/base, dirty-tree policy, and scope exclusions.
2. For public pages, capture status, title, description, visible text, headings, buttons, links, image alt/assets, and source-file mapping. Record inaccessible or missing routes explicitly.
3. For a repository, include only relevant source slices, runtime/config facts, deterministic test outputs, and artifact identifiers. Never include secrets.
4. Hash the packet and pass the digest in the review prompt.
5. Require the reviewer to distinguish packet facts, source observations, inferences, recommendations, and unresolved proof requirements.

## Advisory report contract

Require an explicit scope-coverage statement, a fixed verdict vocabulary, observed facts, exact evidence references, recommendations, blockers, and `MUTATIONS_MADE=false`. For copy reviews, require exact current phrases, why each fails, ready-to-paste replacements, severity, and evidence/implementation risks. For architecture reviews, require requirement scorecards, alternatives, reuse/ownership boundaries, migration stages, and benchmark gates.

The parent must read the durable report back and independently re-check material P0/P1 findings. A reviewer’s confidence, clean transport exit, or claim that it inspected a source is not proof. A reviewer’s local DNS/network limitation does not invalidate a parent-captured packet; report the freshness boundary precisely instead.

## Failure handling

A route-probe timeout, partial output, missing output file, wrong model/provider, or incomplete report is no verdict. Inspect the output/process state before retrying; do not silently substitute another model or provider. Preserve the pinned packet and use only a same-contract fallback or stop.

### Verified default-route recovery

When an explicit provider override returns repeated reconnects/502s or no durable result, use the proven recovery path before changing the candidate: launch a **fresh** `codex exec` with exact model `openai/gpt-5.6-sol`, omit `-c model_provider=...` so Codex uses its configured default route, keep `-s read-only` and `--skip-git-repo-check`, use a disposable `-C` directory, pass one `-o` output-last-message path, and feed a compact pinned packet through stdin. During this recovery, omit `--output-schema`; require JSON in the prompt and validate the complete JSON parent-side. Read the transcript header's actual `model:` and `provider:`; the header is authoritative when the report's human-readable route label is broader. Save a parent-owned copy of the complete output outside the candidate root.

Do not attempt `codex exec resume` after an invocation made with `--ephemeral`; it has no resumable rollout. If continuation may be needed, omit `--ephemeral` on the initial substantive invocation, but still require a fresh complete candidate-pinned report after any transport interruption.

Keep the advisory route separate from candidate acceptance: Sol may recommend, but Hermes records acceptance and the owner separately authorizes deployment, publication, billing, messaging, or other consequential effects.