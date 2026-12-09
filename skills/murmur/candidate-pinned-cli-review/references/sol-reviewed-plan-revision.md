# SOL-reviewed plan revision workflow

Use when an owner asks for a plan to be reviewed/revised by the actual SOL route and then wants execution to follow SOL's recommendation.

## Contract

Treat this as R3 plan work when the plan governs correctness-sensitive implementation, storage, migrations, public APIs, security, production-shaped behavior, or multi-loader parity. SOL is an independent read-only advisor, not an implementer, verifier, acceptance authority, or effect authority. Do not modify source while the SOL review is running.

## Freeze before review

1. Resolve the canonical repository, branch, base commit/tree, project rules, allowed/denied paths, risk/data class, and forbidden effects.
2. Write the initial implementation plan under the canonical workspace's `.hermes/plans/` directory.
3. Hash the plan bytes and create an immutable pin containing the plan path/hash, base identity, references, scope, route, output contract, and `effects: NOT_PERFORMED`.
4. Use a unique versioned brief, transcript, and output path. Require exact candidate/plan identity in the response.

A plan hash is the raw file SHA-256. A pin digest is the SHA-256 of compact sorted-key UTF-8 JSON after omitting only the top-level digest field. Never repair a frozen pin in place; issue a successor with `supersedes_pin_id`.

## Prove and invoke SOL

Run a fresh fixed-marker probe using the installed Codex route before the substantive review. The known-good shape is:

```bash
printf '%s\n' 'Return exactly ROUTE_PROBE_OK and nothing else.' \
  | codex exec -m openai/gpt-5.6-sol -s read-only \
      --skip-git-repo-check --ephemeral -C <trusted-workdir> \
      -o <unique-probe-output> -
```

Require the transcript header to show the actual model, provider, and read-only sandbox. A passing marker proves transport identity only; it does not prove substantive quota or review completion.

Send SOL a compact brief that names only the pinned plan, relevant source/evidence paths, exact review questions, forbidden scans/effects, and a prompt-contained JSON schema. Require `verdict`, scope coverage, prioritized changes, revised plan text, blockers, `mutations_made: false`, `effects: NOT_PERFORMED`, and the reviewed plan/pin identities.

## Timeout and packet recovery

If a substantive review times out, returns no output, or explores broadly without a verdict:

- preserve the original transcript and output state as blocked/incomplete provenance;
- inspect process/output state and do not start a duplicate while the original is active;
- do not treat partial model commentary, exit status, or a passing route probe as a verdict;
- issue at most one compact successor pin/brief, narrowing the named files and forbidding broad repository/cache scans and redundant full-suite work;
- run a fresh route probe and use unique output paths;
- if the successor also lacks a complete exact-identity JSON object, stop with `BLOCKED` unless the owner explicitly changes the route contract.

A wrong working directory or packet error is repaired in the brief/pin, not by changing the repository candidate.

## Adopt SOL's revision

When SOL returns `REVISE` or `ACCEPT_WITH_CHANGES`:

1. Validate the complete JSON parent-side and check exact reviewed plan/pin hashes.
2. Extract `revised_plan_markdown` exactly; do not paraphrase or hand-reconstruct it.
3. Save it as a versioned successor plan, hash it, and create a successor pin that records the SOL output hash and superseded pin.
4. Record which scope moved into optional/follow-on status. Stable release requirements must remain explicit.
5. Begin only the first bounded milestone in the revised plan. Do not launch the entire broad plan because SOL approved its direction.

For parity work, SOL should normally narrow the first milestone to one end-to-end vertical slice—producer, attribution, storage, query/API, preview or mutation, rollback/restore, and failure tests—before generalizing across loaders. Optional client protocols, extension SPIs, automatic watchers, current-master-only backends, or inaccessible upstream implementations must not silently become release gates.

Keep existing release/version metadata unchanged during implementation. Change the public version only after all candidate, package, runtime, and independent-review gates pass. Acceptance, publication, deployment, restart, migration, and messaging remain separate owner-authorized effects.

## Verification

After adopting the successor plan, freeze the first implementation candidate with a new pin. Run parent-owned deterministic gates, inspect changed paths, and obtain a fresh independent read-only verifier for the exact candidate. SOL's plan advisory is not implementation evidence and does not replace candidate verification.
