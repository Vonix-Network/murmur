---
name: hermes-operator-stack
description: Use when Discord Hermes is System Admin/Dev orchestrator, or when comparing Hermes to other agent runtimes.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/hermes-operator-stack sha256:7449fc3d2d715d0a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Hermes operator stack

## Use this skill when

- Discord Hermes must act as Vonix System Administrator / Dev orchestrator.
- The owner asks how Hermes compares to Letta, Agent Zero, OpenHands, Honcho, Zep, Mem0, Daytona, E2B, CrewAI, or LangGraph.
- Web research is down (`web_search` / `web_extract`) on System Hermes Admin.
- A session starts talking about Tecton sidecars from the default Discord Hermes.

## Do not use it when

- The owner named a Tecton source/deploy/runtime path and wants Tecton product work. Load `tectonic-agents-dev`.
- The owner named Venix, Nyx, or another profile. Load `project-locations` and stay in that profile.

## Project boundary routing

Resolve the named Vonix project before dispatch: Home, Venary, and Social are separate source/repository boundaries. Hermes keeps one canonical folder and GitHub rollback lineage per project; sidecars receive only the pinned root and no cross-project authority.

## Authority and safety

- Default Discord Hermes (`/root/.hermes`, `hermes-gateway.service`) is **System Hermes Admin**, not a Tecton tenant runtime.
- Hermes is the only live-host operator. Other agents are later sidecars that return candidates.
- `MUST NOT` give Letta, Agent Zero, OpenHands, Honcho, Zep, Mem0, Daytona, or E2B panel-mcp, KEK, Stripe, or this host's shell.
- Search and extract are independent backends. A working search does not prove extract.
- Config/plugin presence is not activation. A running gateway keeps the backends it loaded at startup.
- Gateway restart, deploy, credentials, and production effects need separate owner authority. Do not bounce the gateway from inside this process.
- A named user-ID authorization is a bounded reversible config edit, not an investigation: execute it, read it back, report the exact line. Do not read adapter/gateway source to rediscover where the gate lives — see `references/discord-allowlist-runtime-boundary.md`.
- A Discord access audit is a different read-only task: separate human authorization from bot ingress, inspect the active profile's policy keys without printing secrets, and report bot bypasses explicitly. `DISCORD_ALLOW_BOTS=mentions|all` bypasses the human allowlist for bot-authored messages; the standard gate does not make that bot-specific. `DISCORD_HOME_CHANNEL` is an outbound/proactive destination, not an inbound channel restriction.
- A bot message passing `DISCORD_ALLOW_BOTS=mentions` is admitted input, not proof that a reply or progress notice will be delivered. Audit the downstream bot-peer notice policy and bot-loop chain guard separately; runtime notices may be suppressed and a follow-up may be rejected as `reply_to_reply` after Hermes answers once.
- Never broaden bot ingress to `all` to solve one peer's silence. Represent trusted and ignored Discord peers by exact snowflake IDs at the adapter boundary, preserve the existing mention gate, reject explicitly ignored IDs before generic admission, and keep all other bot peers on the existing restrictive path.
- Trusted-peer exceptions MUST be transport-local facts on the current source object, excluded from `SessionSource` serialization/deserialization and unforgeable through persisted history. They may enable model progress/status notices and a bounded follow-up, but MUST retain `max_hops`, sliding-window, and cooldown limits.

## Workflow

1. Resolve **which Hermes this is**. IF the owner says Admin / this Discord / default profile, THEN stay on System Hermes Admin. IF they name Tecton, THEN load `tectonic-agents-dev`. **Done when** the operator identity is stated.
2. IF the ask is "replace Hermes" or "add another orchestrator", THEN refuse the swap and map the other product to one sidecar role. **Done when** Hermes remains the loop.
3. IF a Discord bot peer is silent, trace the full path in order: prompt/memory instructions, adapter admission and mention checks, source bot classification, bot-peer notice suppression, bot-loop chain admission, response shaping, and the actual serving process/profile. **Done when** the silence has a source-located cause or remains explicitly unknown; do not treat a reaction, process status, or source presence as a reply proof.
4. IF the owner names one trusted bot and one bot that must remain ignored, prepare an immutable candidate with exact IDs, positive and negative tests, preserved mention gating, and bounded loop limits. Do not apply while the material candidate is under review; a material successor requires a fresh pin and review.
5. IF the candidate is accepted and effect authority is separately present, apply only to the confirmed serving profile, read back the exact active keys, and verify with a substantive ping from the trusted peer plus a negative ping from the ignored peer. **Done when** the trusted message receives model output/progress evidence and the ignored message produces no admitted turn; otherwise report activation or live verification as UNKNOWN.
6. IF research tools fail, THEN diagnose search and extract separately, restore the keyless path in `references/admin-web-research-backends.md`, and prove in a **fresh process**. **Done when** a fresh-process extract returns page text, or a named key/Portal blocker is reported.
7. IF a fresh process works but this Discord `web_extract` still returns Firecrawl, THEN report stale-session and ask the owner to reload the gateway. **Done when** the owner-action is explicit and no in-process restart was attempted.

## How work happens now vs later

| Step now | Later add-on | Still owned by |
|---|---|---|
| Owner asks in Discord; this Hermes inspects and pins | nothing | Hermes Admin |
| Research | restore extract first; OpenHands only as a sandboxed coding worker | Hermes |
| Implement | Grok/Luna/Codex candidates | Hermes acceptance |
| Dangerous compile/test | Daytona / E2B / Modal scratch | Hermes + owner effects |
| Cross-week recall | Honcho or Zep, tenant/admin-keyed | Hermes |
| Overnight digest | Letta sleeptime on non-secret notes | Hermes |
| Isolated GUI | Agent Zero in its own Docker | Hermes |
| Multi-agent crews | do not add CrewAI/LangGraph | Hermes |

Tecton product bets stay in `tectonic-agents-dev` `skill_view(name='tectonic-agents-dev', file_path='references/external-agent-sidecar-policy.md')`. They are not live on this Admin box.

## Owner-directed long-job updates

When the owner explicitly specifies a cadence such as `sleep 90` → status and rejects a notifier or cron path, keep the managed worker untouched and use one direct Hermes-owned status loop. Stop only the duplicate-producing notifier, skip only redundant slow probes or explicitly waived gates, and send concise evidence-bound updates to the exact owner-supplied channel. Treat a direct send result/message ID as transport evidence unless the exact message is independently read back. Stop the loop at the managed job's terminal state and preserve the worker's acceptance/effect boundaries.

See `references/owner-directed-progress-loops.md` for the reusable procedure.

## Interrupts and stop signals

The owner interrupts for a reason and expects it acknowledged as an event, not skipped.

- **An `[interrupt: ...]` marker means your previous turn was cut off mid-action.** Say
  so — one line naming what was halted and whether it had any effect — then wait. Do not
  silently roll into the next tool call as though the turn had completed; the owner reads
  an unacknowledged interrupt as the agent ignoring them, and a follow-up correction
  ("you were supposed to acknowledge the interrupt") costs a whole round trip.
- **`stop` supersedes every in-flight item, including ones the owner approved minutes
  earlier.** Stop means stop the workstream, not just this branch of it. Confirm it took
  effect by inspecting live state (are any workers still running? did any file change?) and
  report that, rather than asserting "nothing is running" from memory.
- **After a stop, report the standing state in one block:** what is untouched and still
  serving, which branch/commit holds uncommitted work, and which items are now explicitly
  parked awaiting the owner's word. That list is what lets the owner resume safely.
- **A pre-stop background job reporting completion is not a reason to resume.** Answer it
  factually — "that job was launched before your stop; here is what it found" — and leave
  the workstream stopped. Do not treat an internal notification as a restart instruction.
- **A burst of interrupts means the PREMISE is wrong, not each individual step.** Several
  corrections arriving in one stretch ("use X", "it should do Y", "that is configurable",
  "the host is here") usually share one root error, and patching each complaint as it lands
  keeps you inside the wrong frame. Stop building, state the corrected premise back in one
  line, and only resume when the owner confirms or the live state proves it. Acknowledge the
  burst once as a whole; five separate acknowledgements still read as not listening.
- **When a correction names a facility (a config surface, a toggle, a channel, a host) that
  your survey says is absent, believe the owner before your grep** — then prove it. Say which
  you found and where you looked, ask for the path if it does not turn up, and do not report
  "it does not exist" as a conclusion. The owner is describing a real system; an absent grep
  hit most often means a different branch, worktree, host, or profile.
- **"We host here" is a constraint on the design, not a deployment detail.** When the owner
  fixes where something runs, re-derive the architecture around that fact immediately —
  transport, memory ceiling, and which side holds the process — rather than continuing a
  design built on the previous assumption.
- **A background job's non-zero exit is often the last command in a pipeline, not the
  job.** `grep -c` returns 1 when it counts zero matches, so "exit code 1" from a
  `... | grep -cE '^error'` shape usually means zero errors — the good outcome. Read the
  output before reporting a failure, and never relay a pipeline's status as the task's.

## Stop conditions

- `STOP` if the owner corrected the identity to System Hermes Admin and the next action would mutate Tecton runtime.
- `STOP` if extract still needs a paid key and no keyless plugin path exists; report the key names only.
- `STOP` before `hermes gateway restart` from inside the gateway. Ask the owner.

## Verification checklist

- [ ] Operator identity stated (Admin vs Tecton vs named profile)
- [ ] No credential values printed
- [ ] Search and extract probed independently
- [ ] Fresh-process proof recorded when extract was changed
- [ ] Stale-session vs failed-config distinguished
- [ ] Sidecars described as candidates only

## On-demand references

| Need | Load |
|---|---|
| Boot context: load all four coordination records in ONE tool call + stale cited-path audit | `skill_view(name='hermes-operator-stack', file_path='references/single-call-boot-context.md')` |
| Live skills-tree preservation gates for profile fleet applies, and idempotent recovery after a failed apply | `skill_view(name='hermes-operator-stack', file_path='references/live-skill-tree-ownership-gate.md')` |
| Keyless Admin search/extract restore | `skill_view(name='hermes-operator-stack', file_path='references/admin-web-research-backends.md')` |
| Agent / face / sidecar pick | `skill_view(name='vonix-agent-catalog')` |
| Luna vs Grok face pack | `skill_view(name='orchestrator-route-packs')` |
| Sidecar isolation | `skill_view(name='sidecar-orchestration')` |
| Tecton-only sidecar map | `skill_view(name='tectonic-agents-dev', file_path='references/external-agent-sidecar-policy.md')` |
| User web-provider plugin shape | `skill_view(name='hermes-plugin-authoring', file_path='references/web-extract-provider-plugin.md')` |
| Gateway restart / stale session | `skill_view(name='hermes-gateway-session-repair')` |
| Discord user-ID authorization: edit the carrying file, read back, runtime-activation boundary | `skill_view(name='hermes-operator-stack', file_path='references/discord-allowlist-runtime-boundary.md')` |
| "What do you know" / bare status sweep across the whole estate | `skill_view(name='hermes-operator-stack', file_path='references/fleet-situation-sweep.md')` |
| "Did we build X?" / "Is port finished?" status checks — and the Windows Rust toolchain fix (MSVC linker blocker → GNU + MinGW, exact commands) when a port is stalled on a build gate | `skill_view(name='hermes-operator-stack', file_path='references/project-status-checks.md')` |

## Preserved Oro rules

These rules come from the Oro version of this skill and are not in the
upstream text. Keep them: they encode operator-specific authority and
effect boundaries.

- **A named continuity record that does not exist is a finding, not a missing step.** When the coordination registry, manager roster, acceptance ledger, or operator handoff is absent after a host move or profile relocation, `ls` the named path on every relevant host, report the exact paths checked and the hosts checked, then reconstruct state from live reads. Never narrate what those records "say" from memory, and never skip the reopen silently. Rebuild them only as an explicit owner-authorized candidate.
