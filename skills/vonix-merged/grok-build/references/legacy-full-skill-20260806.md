---
name: grok-build
description: "Historical compatibility reference only; do not use as operational routing guidance. Load the canonical grok-build skill and prove the live route before dispatch."
---

# Vonix Grok path split (historical pre-CLI-only policy)

> Historical reference only. Current owner policy is authenticated Grok Build CLI only: subscription/default first, then the exact model ID returned by live CLI discovery (currently preferred `grok-4.6`); no automatic Routera/G0I Grok fallback.

Load `hermes-model-routing` before choosing Grok and `evidence-gated-agent-orchestration` for any mutation or delegated result.

## Allowed roles

- R1 read-only worker research and source collection;
- R2 UI/frontend, scoped non-sensitive backend, reversible local/git-safe edits;
- read-only discovery packet for a Terra/Luna brief;
- high-volume iteration with deterministic build/test/runtime gates.

Grok must not:

- downgrade an R3/R4 or ambiguous classification;
- own security classification, billing/control-plane state, production state, or multi-agent arbitration;
- accept its own output or serve as its only verifier;
- receive sensitive context through an unapproved route;
- deploy, publish, post, destroy, alter credentials, or enable billing without separately pinned human authority.

## Provider/plan split

1. Historical orchestration face: G0I Grok 4.5. This statement is retained only to explain the old topology and is not a current selector.
2. Current eligible worker: authenticated Grok Build CLI with the exact model ID returned by live discovery; currently preferred `grok-4.6`.
3. Older G0I fallback instructions are obsolete. Use the approved Luna/native same-contract fallback or stop.
4. Never silently change provider, mechanism, model, or authority.

## Preflight

Run the evidence skill's risk preflight. Any auth/RLS, security boundary, tenant isolation, billing, migration with existing data, production MCP/config, external write, deploy, destructive action, credential operation, or arbitration is at least R3 and flips state ownership to Sonnet. Use Luna direct for correctness-critical implementation.

## Model discovery and invocation

SuperGrok model names vary by account. Run `grok models` and pin an exact returned ID; do not invent `grok-build` as a model name. Record that this invocation is the SuperGrok worker route.

### Mandatory CLI preflight (prevents exit-2 false starts)

Grok CLI flags **change across versions**. Stale skill recipes have already caused `exit 2` before any work (2026-07-23, CLI **0.2.111** rejected `--check`).

Before every production dispatch:

1. Run `grok --version` and record the version string in the parent log.
2. Run `grok models` and pin a returned ID only.
3. Confirm auth with a 1-turn probe that must print a fixed token:
   ```bash
   timeout 45 grok -p "Reply with exactly: GROK_AUTH_OK" -m <pinned-id> \
     --cwd /tmp --output-format plain --max-turns 1 --always-approve
   ```

   **`grok models` prints a false "You are not authenticated." banner** (observed 0.2.111,
   2026-07-25) while still listing models *and* while the auth probe succeeds with exit 0.
   That banner alone is NOT a blocker — the 1-turn probe is the authority. Abort only if the
   probe itself fails to print the fixed token. Do not report an auth blocker to the owner on
   the strength of the `grok models` banner.
4. Run `grok --help` and **only** use flags that appear there. Never copy flags from memory/old skills.
5. If the first real dispatch exits within a few seconds with a small log (`unexpected argument`, `usage:`), treat it as **CLI parse failure**, not worker progress — fix flags, then relaunch. Do not notify “build failed” as a code defect.

### Canonical multi-turn dispatch (CLI 0.2.111+)

`--check` is **gone**. Put the full deterministic verification suite in the prompt/result contract instead.

```bash
mkdir -p /tmp/grok-waves
: > /tmp/grok-waves/<task>.log
grok --prompt-file /absolute/repo/.workflow/<task>.md \
  -m <id-from-grok-models> \
  --cwd /absolute/repo \
  --always-approve \
  --max-turns 100 \
  --disallowed-tools Agent \
  --output-format plain \
  > /tmp/grok-waves/<task>.log 2>&1
```

Launch via Hermes `terminal(..., background=true, notify_on_complete=true)`. Never `nohup` / trailing `&`.

Notes:

- Prefer `--prompt-file` over `-p "$(cat …)"` for long briefs.
- `--disallowed-tools Agent` and/or `--no-subagents` for a single bounded worker.
- Never place credentials in prompts/logs.
- `--always-approve` is execution convenience, not policy authority.
- Optional: `--no-subagents` when the owner requires exactly one agent process.

### Known broken historical flags

| Flag / pattern | Status on 0.2.111 | What to do instead |
|----------------|-------------------|--------------------|
| `--check` | **Removed** — causes exit 2 | Put gates in the prompt; parent re-runs gates |
| `-m grok-build` | Often **not** a model ID | `grok models` → pin the exact ID returned by the live inventory |
| `-p` short single-turn only mindlessly | `-p` / `--prompt-file` without `--max-turns` may behave single-shot | Always set `--max-turns N` for build work |
| shell `&` / `nohup` | Hermes rejects | `terminal(background=true, notify_on_complete=true)` |

If a future CLI restores `--check` or renames flags, **preflight help wins** over this table.

## Candidate brief

Include mission, owned and forbidden paths, input locations, observable requirements, exact verification commands, output schema, failure protocol, tool/turn budget, and explicit effect prohibitions.

Require status `candidate_complete|blocked|needs_escalation|failed`, changed files, evidence references, assumptions, unresolved gaps, observed effects, and confidence. Normalize any “accepted” or “done” claim to candidate status.

## Procedure

1. Inspect the dirty tree and preserve unrelated edits.
2. Pin risk, scope, candidate identity, and gates.
3. Run the **mandatory CLI preflight** (version, models, auth probe, `grok --help` flag allowlist). Abort dispatch if preflight fails.
4. Dispatch one bounded SuperGrok session with flags proven on this CLI version; use disjoint paths for parallel workers. For a bounded background run, set `notify_on_complete=true`.
5. **Do not call `process wait` or repeatedly poll a notify-enabled run.** Continue independent parent work and let the completion notification re-enter the session. If no useful parallel work remains, end the turn rather than blocking on the worker. Use `process wait/poll` only when no completion notification exists or an immediate interactive dependency genuinely requires it.
6. After notification, confirm the worker is **quiescent**. Record **candidate pin**: `git rev-parse HEAD` + `git status --short`. Prefer `grok --continue` / `--resume` for successor repairs in the same cwd rather than cold-starting a new CLI agent (saves re-orientation tokens).
7. Read the actual log **first**: classify `cli_parse_error` (seconds-fast, usage/unexpected-argument) vs `worker_failed` vs `candidate_complete`. Do not trust exit status or RESULT JSON alone.
8. Parent re runs targeted tests/build/runtime probes **only after the pin**, against that digest. If HEAD/owned paths move mid-verify, **invalidate** prior gate results, re-pin, rerun.
9. Prefer composed-artifact gates (generated systemd instance+drop-ins; concurrent runtime lifetime) — template-only or argparse-only is insufficient when the claim is “unit starts” or “mode both serves RPC+bot”.
10. Assign an independent verifier when risk/profile requires it; verifier must pin the same candidate digest and reject moving trees.
11. Record acceptance and effect authority separately.
12. If a new CLI/process breakage was discovered, **patch this skill + `references/headless-dispatch.md` (and any stale sibling runbook) in the same session** before the next dispatch.

### Background-notification pitfall

`notify_on_complete=true` is itself the waiting mechanism. Pairing it with `process wait` defeats asynchronous delegation, blocks useful parent work, and creates unnecessary status chatter. Dispatch once, work elsewhere, then consume the single completion event.

Reuse a warm continuation only when the repository, scope, and risk pin remain valid. Issue a successor pin when scope/risk changes.

## Escalation

- R3/R4 or ambiguity discovered: stop effects and flip to Sonnet state ownership.
- Sensitive work: use only approved route; otherwise `E-SENSITIVE-ROUTE`.
- SuperGrok failure/unavailability or plan replacement: record the reason, notify the owner, then use the verified G0I Grok worker path if authorized.
- Same deterministic gate fails twice: preserve useful discoveries and escalate repair to Terra/Luna as routing requires.
- Claimed artifact/test does not exist or evidence conflicts: `E-EVIDENCE`; reject candidate.
- Worker tries to accept/authorize: `E-STATE-OWNER`; normalize to candidate.

Do not keep Grok merely because it is cheaper after risk requires another tier.

## Verification

- CLI preflight ran: `grok --version`, `grok models`, auth probe, flag allowlist from `grok --help`
- No stripped/removed flags used (notably do not send `--check` on 0.2.111+)
- Discovered model ID was used (not the word `grok-build` unless models lists it)
- SuperGrok/Grok Build was the selected candidate worker; any separately authorized alternate route has its own visible route pin
- The worker was not used as a hidden replacement for the configured Luna face, verifier, or acceptance authority
- Risk stayed R0–R2 or was escalated before further effects
- No sensitive data or credential values entered prompts/logs
- Actual changed scope matches the pin
- Worker was quiescent before gates; candidate HEAD recorded before and after the gate suite (match required)
- Fast exit-2 parse failures were classified and re-dispatched, not treated as code defects
- Parent reran required gates at the candidate digest, including composed-artifact checks where relevant
- Successor work reused warm CLI continuation when same repo/scope allowed
- Grok did not accept its own work or authorize an effect
- Skill/reference was patched if a new CLI drift was found this session
