# Codex Luna same-contract fallback

Use this fallback only after the designated Grok implementation lineage or route is unavailable, and only when the owner has authorized continuation of the same candidate work. This is a candidate implementation lane, not acceptance or deployment authority.

## Preconditions

1. Preserve the rejected candidate unchanged and record the exact verifier report path.
2. Create a successor worktree from the pinned base. Copy the allow-listed candidate files with mode preservation (`cp -a`), including expanded untracked fixture files; do not mutate the rejected candidate.
3. Create a successor session pin containing predecessor candidate/digest, exact allowlist, forbidden effects, route, and required repair gates.
4. Write a compact brief containing only the concrete verifier findings, source locations/report path, required regression tests, and preserved invariants. Do not paste full logs or resend the whole repository.

## Verified invocation shape

This exact shape successfully ran Luna verifier-directed repairs in a successor candidate:

```bash
codex exec \
  -C /absolute/successor/source-candidate \
  -s workspace-write \
  -m openai/gpt-5.6-luna \
  -o /absolute/evidence/luna-last-message.txt \
  resume <verified-luna-session-id> - \
  < /absolute/evidence/compact-repair-brief.md \
  > /absolute/evidence/luna-output.txt \
  2> /absolute/evidence/luna-stderr.txt
```

The session ID must be read from the live worker metadata; never guess or reuse an unrelated verifier ID. Keep the candidate path isolated and forbid production, credentials, commits, pushes, service changes, and deployment in the brief.

## Read-back and gates

A zero exit or `candidate_complete` claim is not proof. Parent Hermes must:

- read the last message and reconcile every changed path against the filesystem;
- verify the intended mode on direct runtime scripts;
- run focused tests, compile/self-test, diff checks, and the project build independently;
- materialize dependencies inside a Next/Turbopack candidate when needed—do not use a `node_modules` symlink outside the candidate filesystem root;
- expand untracked directories before manifest hashing;
- freeze a mode-aware manifest/digest after the final gates;
- run exactly one fresh independent read-only Sol review against that exact successor.

If Sol rejects, create another successor pin and route only the concrete findings back through the same implementation lane. Do not patch the rejected candidate in place, reuse its acceptance evidence, or launch overlapping reviewers.

## Cost and owner-facing updates

When the owner signals excess work or asks for progress, stop exploratory retries and report only: completed evidence, current exact candidate/verifier state, remaining gates/effects, and a bounded ETA with uncertainty. Prefer one compact repair brief, one parent gate sequence, and one fresh verifier per material candidate. Never trade away candidate identity, independent verification, or effect authority to save tokens.
