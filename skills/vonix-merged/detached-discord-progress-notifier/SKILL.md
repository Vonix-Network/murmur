---
name: detached-discord-progress-notifier
description: Use when periodic Discord updates need detached read-back.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: discord
---

<!-- provenance: hermes-oro:discord/detached-discord-progress-notifier sha256:7f4650af20507f67; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: category -->
# Detached Discord progress notifier

Use for owner-authorized progress updates for long-running transfers, builds, scans, backups, or transforms.

## Contract

- Keep the interactive Discord turn status-only; never run the periodic sender inside the gateway/agent turn.
- Require an explicit owner-supplied or live-verified target channel ID. Do not infer a destination from a display name.
- Read only an atomic status file from the managed worker. Do not expose credentials, signed URLs, raw environment values, or sensitive payloads.
- Use a detached, tracked notifier with its own exclusive lock, bounded interval, hard runtime watchdog, atomic state, and durable delivery log. `flock` is NOT present in git-bash on Windows — take the lock with an atomic `mkdir <state>.lockdir` plus a stale-lock reclaim (older than ~30 min), otherwise the notifier exits instantly and posts nothing while looking installed.
- Send with the configured Hermes CLI using a file-backed body: `hermes -p <profile> send --json --to discord:<channel_id> --file <message>`. This is a control/message path, not an LLM turn. Select the active profile explicitly so the sender uses the intended account and configuration. Use an absolute body path native to the executing OS: `/home/...` on Linux, or `C:/Users/...` for a native Windows executable; do not pass MSYS `/c/...` paths to a Windows-native sender.
- Do not substitute stdout, a terminal heartbeat, an active notifier PID or a local status file for delivery to Discord. Prove one real send and exact-message read-back before promising chat updates; then retain read-back evidence for recurring posts.
- Choose cadence explicitly: default to change-only updates, but honor an owner's request for a heartbeat every specified interval even when progress is unchanged. An unchanged heartbeat must say there is no new progress, not imply ongoing edits. When using signatures, store `<signature>|<terminal>` but compare **only the signature field**; comparing the whole record against a bare signature creates duplicate cards.
- Check managed-worker liveness against the real PID. In git-bash `ps -W` prints `PID PPID PGID WINPID`, so a Windows PID appears in column 4 — grepping column 1 reports a live worker as exited and the notifier posts a false terminal card.
- Report controller liveness, an in-flight provider request, provider backoff, a received model response, completed tools and source edits as distinct phases. A waiting HTTP client or live retry supervisor is not evidence the model is thinking or implementing; use “request pending” or “waiting to retry,” not “worker active,” when that is all the evidence supports. For fleet status, show the actual executing builder count separately from queued lanes, controllers and notifiers; an active supervisor plus sender is not several running agents. Distinguish implementation, full validation, packaging and owner-designated review, so executed focused tests cannot be mistaken for a completed final test runner.
- Verify before claiming delivery: fetch the exact returned message through Discord REST in process memory, require exact message ID and channel ID, and compare the full body. A sender success response alone is provisional.
- On uncertain delivery, fail closed instead of blindly retrying and creating duplicates. Retain the attempted body/signature, send phase, any receipt and last verified delivery time so a replacement can reconcile the uncertain tick. A CLI send timeout is an unknown delivery outcome, not proof that no message was posted. Record notification failure separately from build state; a failed sender does not prove that the worker failed.
- Prove sustained reporting under the actual worker load: a successful initial send and an `ARMED` state do not prove recurring delivery. Require a subsequent scheduled post with exact-message read-back, and detect stale verified-delivery timestamps using the configured interval plus the bounded send/read-back budget. If the notifier stops or its verified receipt becomes stale, report delivery as degraded instead of repeating that updates are active. Diagnose the actual transport failure before selecting a replacement; do not turn a failed retry or untested backend into a canonical workaround.

## Message shape

Use a short admin-facing status card or plain Markdown:

- current progress and total;
- rate with units and threshold when relevant;
- human-readable transport/state;
- safety boundary and effects not performed;
- next gate or blocker.

Do not expose internal secrets, tokens, signed URLs, raw logs, or unnecessary infrastructure detail.

## Verified implementation pattern

1. Confirm `hermes send --help` and `hermes send --list discord`.
2. Bind the explicit owner-supplied destination or live-verified origin thread. Inspect the live target list, but do not treat an empty discovery cache as proof that an explicit ID is unusable; never replace that ID with a guessed channel.
3. Perform one native send and independent read-back through an available approved connector/backend: fetch only the returned message ID in the exact channel and compare its complete content with the native sender's serialized body. The CLI can trim terminal file whitespace; record that transformation instead of weakening comparison to a substring. Keep authentication inside the approved backend, never argv, logs or model context. A `success: true` + `message_id` response alone is provisional.
4. Record the initial verified message and avoid creating another immediate card when the recurring sender starts. Remove a proven duplicate only through an available authorized deletion path; do not assume a Discord administration tool exists.
5. Start the recurring notifier detached with a delay before the first tick if the initial update was already sent, and pre-seed the state file with the current signature so the first cycle does not repost.
6. Read back the notifier state, delivery log, process lineage, and the managed worker status.
7. Keep progress cadence in the notifier itself; do not rely on interactive turns or a cron agent that can be killed by inactivity.
8. **In change-only mode, silence between changes is success, not failure.** Do not shorten the interval or remove the signature gate merely because the notifier is quiet. In an explicitly requested fixed-heartbeat mode, post the unchanged state at the agreed interval. For a no-cron request, keep scheduling inside the detached notifier; do not create a cron job. After a worker replacement, rebind and read back the live notifier before claiming periodic updates are active again.

## Terminal state and lane handover

- **A worker's report file on disk is not completion.** Workers write `REPORT.json` before their final turn, so
  `report exists → COMPLETE` posts a terminal card while the process is still editing. Terminal requires the
  managed PID to be **gone**; when a report exists and the PID still lives, report the state as `finalising`.
- **Quiesce the sender before replacing its managed worker.** Stop the old notifier's sends before intentionally stopping the old worker; otherwise it can publish a false failure during the handover gap. Rebind the successor PID and status path, then restart and read back the notifier. If the owner takes over directly, replace model-specific labels and counters with the actual implementer and current gate phase rather than presenting the abandoned model's history as new progress.
- When a lane finishes and a new one starts, rebind the existing notifier rather than running duplicate senders for the same workstream. For a serial-to-fleet transition, render per-lane phases and changed-source/artifact counts from the fleet ledger, not the abandoned serial candidate's counters. Reload only the owned notifier when its code was already loaded, then verify the live target/cadence and a real successor delivery; an edited script plus an old active PID is not a successful rebind.
- When updates were requested through completion, follow the whole workflow: implementation → fresh gates → owner-designated review → final disposition. A builder exit or review handoff is a phase change, not completion. Stop on the authoritative final completion/blocker or owner stop, and label a notifier watchdog expiry as incomplete rather than done.
- When replacing a local heartbeat with a real sender, verify the old reporter's exact PID/command before stopping it; preserve the build worker. Read back the successor's target, cadence, process and first verified delivery.

## Evidence

Retain the notifier script hash, channel ID/name, verified message IDs, delivery/read-back status, interval, state path, and terminal result. Report the destination and evidence, not the credential source value.

