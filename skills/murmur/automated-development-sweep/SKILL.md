---
name: automated-development-sweep
description: Use when the user asks for an overnight/zero-findings development workflow: fan out subagents to sweep code for issues, integrate fixes, repeat review waves until no actionable findings remain, and create a cron watchdog/checkpoint so work can survive connection drops.
license: MIT
author: Hermes Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/automated-development-sweep sha256:f1643187770c4be0; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Automated Development Sweep

## Overview

This is the canonical "overnight" development workflow for large or high-stakes code changes. It combines a main-thread integrator, large fan-out review/fix waves, durable file-backed status, and a cron watchdog so a dropped chat connection does not strand the task.

The main thread remains responsible for truth: it owns the repo, integrates patches, runs tests, verifies claims, and decides whether another sweep wave is needed. Subagents are disposable reviewers/builders. Cron is a safety net and checkpoint reporter, not a substitute for verification.

## When to Use

Use this when the user asks for any of:

- "perfect", "best possible", "100% ready", "no issues left", "sweep until clean"
- overnight or long-running code cleanup/review/fix work
- multi-module feature work where independent reviewers can inspect different layers
- abandoned/forked projects that need industry-grade polish before release
- a workflow resilient to Discord/SSH/browser/session connection drops

Do **not** use this for tiny single-file edits, read-only answers, or tasks that need repeated user decisions. Ask only if the target repo or success criteria is genuinely missing.

## Required Setup

1. **Load companion skills first.** At minimum load `delegating-parallel-builds`. Add `requesting-code-review`, `systematic-debugging`, `test-driven-development`, or domain skills as applicable. Completion: the active rules/pitfalls for fan-out, testing, and the project domain are in context.

2. **Establish repo truth.** Run `git status --short --branch`, identify build/test commands, inspect existing plans/issues if relevant, and record the baseline. Completion: you can name the workdir, branch, dirty files, and the exact verification commands you will use.

3. **Create a durable wave directory.** Use `.hermes/waves/<YYYYMMDD-HHMM>-<slug>/` in the repo. Store:
   - `status.md` — owner, objective, current phase, subagent handles/results, integration decisions, next step.
   - `heartbeat.json` — updated by the main thread after every meaningful action.
   - `findings.md` — normalized findings table, including waived/duplicate reasons.
   - `verification.log` or linked command logs.

   Completion: a future session can read the directory and know exactly whether to resume, wait, or report done.

4. **Install a cron watchdog before long fan-out.** Create a self-contained cron job that checks the wave directory and reports/resumes if the main heartbeat goes stale. Use `attach_to_session=true` so replies have context.

   Template:

   ```python
   cronjob(
       action="create",
       name="dev-sweep-watchdog <slug>",
       schedule="30m",
       repeat=16,
       deliver="origin",
       attach_to_session=True,
       workdir="/absolute/repo",
       enabled_toolsets=["terminal", "file", "delegation"],
       prompt="""
You are the cron watchdog for an automated development sweep.
Repo: /absolute/repo
Wave dir: /absolute/repo/.hermes/waves/<id>
Rules:
- Do not create more cron jobs.
- Read status.md and heartbeat.json first.
- If status is DONE, report the final verification summary and stop doing work.
- If heartbeat is fresh (<45 minutes), only report concise progress; do not duplicate active edits.
- If heartbeat is stale, resume from status.md: integrate finished subagent findings, run the documented verification commands, and either dispatch the next review wave or mark DONE.
- Never claim success without real command output recorded in verification.log.
""",
   )
   ```

   Completion: the cron job id is written into `status.md`. If the parent session drops, the job has enough context to continue or alert.

## Wave Loop

Repeat this loop until no actionable findings remain or only explicitly accepted low-priority risks are left.

### 1. Plan the wave

Define 3–10 independent lanes. Prefer one big wave for development speed unless the change is a fleet deploy or has irreversible side effects. Good lane shapes:

- architecture/API correctness
- persistence/schema/migrations
- concurrency/threading/lifecycle
- security/secrets/input validation
- performance/hot paths
- tests/CI/release packaging
- documentation/operator UX
- domain-specific parity against upstream/CoreProtect/etc.

Completion: every lane has a crisp goal, read scope, write permission (if any), and required output format.

### 2. Dispatch subagents

Use `delegate_task(tasks=[...])` for independent lanes. Pass all constraints explicitly: repo path, branch, user style, forbidden operations, test command, and expected result schema. For review-only lanes, require findings with file:line evidence and severity. For fix lanes, require a patch summary plus exact verification output.

Recommended result schema:

```markdown
## Verdict
PASS | FINDINGS | BLOCKED

## Findings
| id | severity | file:line | issue | fix |

## Changes Made
- file/path — summary

## Verification
- command: result

## Residual Risks
- ...
```

Completion: `status.md` lists each lane and handle. The main thread continues with local checks while subagents run; it does not sit idle.

### 3. Integrate, do not trust

Subagent summaries are self-reports. The main thread must verify every side effect:

- inspect `git diff` and changed files
- run targeted tests for the touched area
- reject vague findings without file/line evidence
- dedupe findings into `findings.md`
- apply fixes in the main repo only after understanding them

Completion: every finding is one of `fixed`, `duplicate`, `waived-with-reason`, or `deferred-with-owner`.

### 4. Verify the integrated tree

Run the repo's real verification gates. For code, that usually means format/lint/unit tests/build; for mods/plugins, include the relevant boot/runtime harness if available. Capture real output in `verification.log`.

Completion: there is fresh command output after the last integrated change. If a gate fails, the next action is a fix wave, not a final report.

### 5. Sweep again

Launch a new adversarial review wave focused on the changed areas and the previous wave's blind spots. Explicitly tell reviewers what was fixed and ask them to find what remains. Continue until:

- all P0/P1/P2 findings are fixed and verified;
- P3 findings are either fixed or explicitly accepted; and
- the final adversarial wave returns no new actionable issues.

Completion: `status.md` has a final wave marked `clean` with verifier names/tasks and command output.

## Cron/Connection-Drop Discipline

- Update `heartbeat.json` after every tool batch, subagent dispatch, integration, and verification command. Include `phase`, `last_action`, `next_action`, and ISO timestamp.
- Keep `status.md` self-contained. A fresh session should never need hidden chat context to resume.
- Cron should be conservative while the heartbeat is fresh; duplicate editors cause merge damage.
- If cron resumes after stale heartbeat, it must first run `git status --short --branch` and read `status.md`, then continue from the next listed action.
- Remove or pause the cron job when DONE. If you cannot remove it, mark `status.md` DONE so future ticks only report completion.

## Common Pitfalls

1. **No durable status.** A chat transcript is not a recovery artifact. Always write `status.md` before dispatching long waves.
2. **Cron without a stale-heartbeat guard.** This creates duplicate agents editing the same repo. Cron resumes only when heartbeat is stale.
3. **Trusting subagents.** Verify patches, files, URLs, and command output yourself before reporting success.
5. **Stopping after one wave.** The point is repeated adversarial sweeps. One review wave is not the overnight workflow. A truly independent re-review routinely finds HIGH-severity issues the first fix wave never flagged — verified 2026-07-12: after round 1 fixed 5 findings (2 CRIT/3 HIGH) and every gate went green, an independent round-2 review found 2 NEW HIGH (a credential-mint route with no RBAC/scope guard; an invite path that let an admin grant a role above itself) that round 1 never looked at. So the re-review must re-audit routes/handlers the first wave declared clean or never touched — NOT only the changed lines. Frame the re-review prompt as "assume the first pass missed something; independently enumerate every privileged route and re-check each," not "verify these fixes."
5. **Mixing side effects into review lanes.** Read-only reviewers should not write. Fix agents need disjoint scopes or a main-thread integration plan.
6. **Unbounded perfection.** "No issues" means no actionable findings under the agreed severity threshold and verification gates, not mathematical proof.
7. **Forgetting to close cron.** A stale watchdog that keeps posting after DONE is noise. Remove/pause it or mark the status DONE.
8. **Trusting a batch's "completed" status without inspecting on-disk output.** A `delegate_task` batch can report every lane `completed` while individual workers actually died on their FIRST API call — e.g. `HTTP 403: Your Pro plan has expired` or a provider auth/quota error (verified 2026-07-12: 2 of 4 lanes died on api_calls=1 with a 403, batch still summarized "✓ completed"). The wasted lanes leave NO files. After any batch, verify each lane by its concrete artifact on disk (`search_files`/`git status` for the module/file it was supposed to create), not by the summary. Re-dispatch ONLY the lanes whose artifact is missing (the "gap"), never the whole batch — re-running finished lanes wastes credits and can clobber good work. Cost-sensitive operators will interrupt with `/stop` if a batch is burning tokens; `/stop` cancels every running background subagent.
10. **Trusting a readiness doc / launch auditor that describes an OLD candidate.** A checked-in `FINAL-STATUS.md`, `data-lifecycle.md`, or `launch-readiness-audit.py` can be frozen against a stale commit (verified 2026-07-14: the status doc cited an old SHA, "158 Rust tests", and "dashboard build failing" while the live tree had 253 tests, a passing build, and handlers already returning honest 503s — several "blockers" and "returns fake {ok:true}" stub claims were simply FALSE against current source). Before executing any plan derived from such a doc: (a) re-verify each specific claim against current source with `search_files`/`read_file` — do NOT re-implement work the tree already has; (b) many launch auditors key their PASS/BLOCK off literal doc TEXT (e.g. a script greps `data-lifecycle.md` for `deletion is **Absent**` and blocks while that string is present) — once the code genuinely exists, the honest fix is to UPDATE the doc marker to match reality, which flips the gate truthfully. Reclassify stale "fabrication" findings as already-honest rather than churning code to un-fake something that isn't faked. Keep the distinction sharp: source-PASS is not production-GO — external/human/live-infra blockers (live DB/RLS drill, Stripe test-mode, deploy/rollback, restore RTO, named approvers, legal sign-off) cannot be closed by code and must stay BLOCKED with a NO-GO until real evidence exists.

11. **Panicking at the standalone-file lint after write_file/patch on Rust `async fn`.** The per-file syntax check that runs after `write_file`/`patch` defaults to Rust edition 2015 and flags EVERY `async fn`/`async move` as `error[E0670]: async fn is not permitted in Rust 2015` — including in files it didn't touch (it even flags `async fn main` in an untouched `main.rs`). This is a FALSE ALARM when the crate's `Cargo.toml`/workspace is edition 2018/2021/2024 (as virtually all modern crates are). Do NOT rewrite code to appease it. The authoritative check is an in-crate build: `cargo check` / `cargo test` from the crate root. If in-crate `cargo check` is exit 0, the edition lint was noise. (Same principle generalizes: trust the project's real build/test toolchain over a tool's isolated per-file linter.)

12. **Assuming background delegations survive a restart.** Background `delegate_task` children are process-local: a gateway restart / `/new` / process exit KILLS them and discards their work (a foreground finish is lost too). The ONLY durable recovery artifacts are (a) git commits and (b) the wave-dir files — so COMMIT AFTER EVERY MEANINGFUL STEP (migration written, module wired, tests green) with a descriptive message, and keep an `OVERNIGHT-BRIEF.md`/`status.md` in the repo that a fresh session can resume from. For multi-hour autonomous "finish it while I'm away" work, drive the heavy lifting on the MAIN THREAD with per-step commits (survives restarts) rather than one long-lived background delegation; reserve the cron watchdog for stall-detection + resume. Note the cron per-tick hard interrupt (~3 min) means a single tick cannot do hours of work — cron nudges/reports, the committed state carries the progress.

## Verification Checklist

- [ ] Relevant companion/domain skills loaded
- [ ] Repo, branch, dirty state, and verification commands recorded
- [ ] `.hermes/waves/<id>/status.md` and `heartbeat.json` created
- [ ] Cron watchdog created with self-contained prompt, workdir, repeat limit, and stale-heartbeat behavior
- [ ] Subagent lanes dispatched with explicit scopes and result schema
- [ ] Findings normalized, deduped, fixed/waived/deferred with reasons
- [ ] Every dispatched lane confirmed by its on-disk artifact (not the batch summary); missing lanes re-dispatched as the gap only
- [ ] Progress committed to git after each meaningful step (survives restarts; background delegations do not)
- [ ] Integrated tree verified with real command output after the last change
- [ ] At least one final adversarial sweep found no new actionable issues
- [ ] Cron removed/paused or status marked DONE
- [ ] Final report states pass/fail, key files, verification commands, residual risks only
