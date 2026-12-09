# Worker-agent quality and Routera KB bridge

## Trigger
Use when configuring Tecton/Venix worker identity, live shared KB access, tenant candidate submissions, the shared-learning curator, or Minecraft Developer/Server Manager agent quality.

## Worker contract

Workers are not support/chat bots. Every substantive task should produce a trace:

`request -> research -> learned KB citation -> current live evidence -> verified solution/fix -> verification -> blocker or acceptance boundary`

Confidence, a KB hit, a model response, or an API acknowledgement is not evidence. Volatile facts (Minecraft/loader/Java versions, dependencies, releases, licenses, advisories, panel state, and provider routes) need fresh authoritative/current research. Reusable lessons must include worker role, research, evidence, verification, and unresolved blockers. Submission never means curator acceptance, global promotion, deployment, or effect authority.

## Venix KB bridge

A safe Venix bridge may expose two bounded tools:

- `search_tecton_knowledge`: read-only search of the synchronized tenant-agnostic mirror, with file-type, size, query-length, and result caps. Return source paths and short snippets only; do not write the mirror.
- `submit_tecton_candidate`: authenticated control-plane submission requiring `kind`, `title`, `body`, `worker_role`, `research`, `evidence`, and `verification`. It returns pending/rejected-for-review only. Missing route/token/scope must fail closed as `blocked:kb-submission`.

Smoke test the actual Hermes profile with configuration validation, MCP discovery, connection, and one real bounded search. Search success proves mirror access, not authenticated submission or production deployment.

## Curator route gate

Pin all fields together:

- Hermes/provider alias: `routera_openai`
- protocol: OpenAI chat completions
- endpoint: `https://api.routera.one/v1/chat/completions`
- catalog model: `gpt-5.6-luna`
- runtime model: `openai/gpt-5.6-luna`
- `reasoning_effort`: `xhigh`

Use a redacted request receipt containing provider alias, protocol, endpoint, models, effort, and prompt length; never include prompt, response, or credential. Fail closed on any environment override, missing API key, non-unique model row, empty base URL, wrong protocol, or endpoint mismatch.

The provider registry may label the type generically (`openai`). Do not accept that label as proof of Routera. Prove the exact base URL and protocol from the provider/model registry, then bind the canonical alias. A successful direct Routera probe does not prove the DB registry, timer, queue movement, or live deployment.

## Queue lifecycle and privacy

Use `pending -> processing -> scrubbed-review -> promoted/rejected`, with bounded leases, attempts, claimed timestamp, and last error. Raw tenant residue must be rejected before global insertion. Re-scrub after queue claim is defense in depth, not permission to silently turn raw PII into global content. Global writes require the explicit scrubbed gate plus fresh residue scans and dedup.

## Live-vs-candidate evidence

Repository migrations, systemd units, profile/SOUL changes, and code are candidates until deployed. For acceptance, independently verify: migration application, provider registry read-back, authenticated route, agent token scopes, active service/timer state, queue state transition, and curator receipt. Never report a candidate service or route as running merely because its files exist.

## Minecraft role quality

Server Manager owns current panel evidence, player impact, reversible operations, rollback, and health read-back; missing file/SFTP/restore effectors are explicit blockers. Developer remains propose-only until signed role, scratch build runner, trust-gated delivery, and artifact pipeline gates exist; require reproducible crash evidence, version/dependency/license matrix, bounded build, tests, boot proof, artifact hash, rollback, and independent review. Code Reviewer is read-only and never ships. 

## Session pitfall

If a broad implementation worker spends its budget on repository archaeology and times out without a verifiable patch, stop delegating broad scope. Keep the worktree intact, inspect the exact owned files, and finish with smaller bounded edits plus deterministic tests. Treat worker self-reports as candidate evidence only.
