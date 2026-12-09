# Tecton Worker-Agent Finish — Session Reference

This reference records reusable reproductions from the 2026-08-04 Tecton worker-agent review. It is intentionally session-specific; the parent skill contains the durable rules.

## Candidate scope

- Worker posture: Venix SOUL/bot directive and agent-turn contract.
- KB boundary: authenticated `kb:read` / `kb:submit`; submit enters `kb_promotion_queue`, never direct global-table writes.
- Curator route target: distinct `routera_openai`; catalog `gpt-5.6-luna`; runtime `openai/gpt-5.6-luna`; Routera base `https://api.routera.one/v1`; client `/chat/completions`; `xhigh`.
- Queue: lease, stale reclaim, scrub/raw-residue gate, retry/backoff, idempotent promotion.
- Service: oneshot curator plus 12-hour timer, credential paths only, no credential values in reports.

## Independent rejection findings

Sol read-only verification rejected the candidate for three correctness defects:

1. `model_binding.py` manufactured a `luna` alias. Exact route identity must bind the actual catalog model; friendly aliases are not evidence.
2. `queue_drain.py` required a Python dictionary for JSONB. A valid JSONB string-form payload was rejected before promotion. The boundary must accept decoded JSON and string-form JSON, decode safely, then validate object shape.
3. `run_curator_cycle.py` returned top-level success with `failed: 1`. A oneshot worker must exit nonzero or emit an explicit failed verdict when any row fails.

The rejection was valid even though the scoped Python suite passed. The missing cases were production-representation and mixed-result tests, not generic unit coverage.

## Good evidence observed

- Tenant-runtime suite: `148 passed`.
- Rust initial run: `363 passed`; a later rerun had one unrelated concurrent `agents_cfg` failure, so it could not be used as a clean final acceptance gate.
- `systemd-analyze verify` passed with unrelated host deprecation warnings.
- Bot self-test confirmed missing local executors return `allowed=False`, `result=None`.
- A database backup was created and checksum/readability verified before any attempted migration.
- Candidate package checksums passed.
- No migrations, service activation, credential provisioning, or production cutover occurred after Sol rejection.

## Test fixtures to retain in future waves

- Queue row whose `payload` is a decoded `dict`.
- Queue row whose `payload` is a valid JSON `str`.
- Malformed JSON string and valid non-object JSON values.
- Global-write failure after a committed lease.
- Mixed queue: one promoted, one rejected, one retryable; assert process failure status.
- Generic provider row with the right model but wrong alias/base URL; assert exact-route rejection.
- Empty queue with missing curator credential; assert startup failure, not success.
- Approved tool with no local executor; assert blocked/false, never fake execution.

## Operational stop conditions

Stop before live effects when any of these occur:

- synthetic provider/model alias;
- untested JSON representation mismatch;
- top-level success despite failed rows;
- missing or placeholder curator credential path;
- service `ExecStart` points at a tree that was not staged;
- migration SQL does not match live columns/constraints/roles;
- independent verifier rejects or candidate changes after verification.
