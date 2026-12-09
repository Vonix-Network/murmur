# Nyx deployment gates

Use this procedure for an owner-authorized Nyx update. Acceptance and deployment are separate: a healthy current service does not make a failing candidate deployable.

## Procedure

1. Pin the remote candidate: read PR head SHA, merge base, changed paths, branch state, required checks, and exact release source. Re-read `git log --oneline -1` and `git status --porcelain` immediately before building or deploying.
2. Run local deterministic gates on that exact tree: `cargo fmt --all -- --check`, `cargo clippy --workspace --all-targets --no-deps -- -D warnings`, `cargo test --workspace`, `cargo build --release`, and repository-specific hygiene checks.
3. Require every mandatory remote review/security check to pass. A failed audit or required reviewer blocks merge even when local tests pass; do not suppress, ignore, or relabel the finding without a separately reviewed successor.
4. Inspect live state read-only: unit, executable path/hash, PID/start time, restart count, config path, and recent journal. Never assume the repository's install path or an old handoff document is current.
5. Run the exact production readiness command before any activation:

   ```bash
   ssh vonix '/opt/nyx/bin/nyx-rs check --config /opt/nyx/etc/nyx.yaml'
   ```

   Require exit `0` and `READY`. Read each check. Config parsing, schema count, and allowlist/catalogue agreement do not prove that the wiki corpus, MCP/tool lanes, provider environment, persona files, or Discord route are available.
6. If production readiness reports an unset corpus path or unavailable tool lanes, stop before restart. Do not inject credentials, alter unrelated production configuration, or treat a synthetic local fixture as production evidence. Synthetic fixtures are useful only for regression coverage and must be labeled as such.
7. Stage only tracked release inputs using the repository's existing install procedure. Preserve `/etc/nyx.env`; inspect variable presence without printing values. Install the reviewed systemd/polkit files when in scope, then run `systemctl daemon-reload`.
8. Restart only after the prior gates pass. Read back `systemctl is-active`, a changed PID/start time, `NRestarts=0`, clean startup journal, Discord `READY`, and a real text support reply. Voice remains disabled unless separately authorized.
9. If post-restart verification fails, restore the verified pre-deploy release, daemon-reload if units changed, restart, and verify the text path before reporting recovery.
10. Trace the requested user-facing capability to its actual handler and fallback lane before deployment. A status/ping implementation does not prove that a listing tool, MCP fallback, Discord command, or `/chat` path uses the same source; run a route-specific probe that would expose stale data.
11. Build release artifacts only after the final source edit, and record their hashes. Never deploy a release binary built before the last repair; preserve unrelated dirty worktrees by using an isolated clean checkout.
12. After installation, verify the running process executable hash (`/proc/<MainPID>/exe`), not only the copied file. For registry work, query the signed live chat route and assert the complete server count plus authoritative join values; a direct backend response or `active` unit is not user-path proof.

## A rules-only change and a code change are two different deploys

The bot's behaviour document is read **from disk at runtime** (`agent.system_rules_path`),
while the guard that enforces it lives in the binary. They deploy separately, and a
single "deploy" claim that covers both is wrong for whichever half did not run.

1. **Prompt/rules file (`SYSTEM.md`, persona): live on restart, no rebuild.** Back up first
   (`cp -p SYSTEM.md SYSTEM.md.pre-<reason>-<stamp>`), scp the file, then restart and
   confirm the readiness line shows `PASS system rules <path>` — the checks list the path it
   actually loaded, so a silent path mismatch is visible there. Re-assert ownership and mode
   against the pre-image (`root:root 644` here; the service user must be able to read it).
2. **Code change: build, install, restart.** Only after the last source edit
   (`references/nyx-deployment-gates.md` step 11). Install to the unit's `ExecStart` path
   with explicit owner/mode (`install -o root -g root -m 0755`), then restart and re-read
   the hash from `/proc/<MainPID>/exe`.
3. **Back up both, and record both pre-images.** A rules deploy does not back up the
   binary and vice versa; a rollback that restores one half silently reinstates an
   inconsistent pair.

### The binary is named after the bin target, not the package

`cargo build --release -p nyx-cli` writes `target/release/nyx` because
`crates/nyx-cli/Cargo.toml` declares `[[bin]] name = "nyx"`. `ls target/release/nyx-rs`
fails with "No such file or directory" on a build that succeeded — read the `[[bin]]`
name, or `ls target/release | grep -E '^-rwx'`, before concluding the build broke.

### Check the toolchain floor against the target, not your own box

A local release binary runs on the target only if the target's glibc is **equal or
newer**: compare `objdump -T <bin> | grep -oP 'GLIBC_2\.\d+' | sort -uV | tail -1`
against `ldd --version` on the host. Building on an older libc for a newer host is fine;
the reverse ships a binary that fails to start with a GLIBC version error that reads
like a corrupt download.

### Prove the behaviour changed with the same question before and after

A readiness pass and a changed binary hash prove the artifact; they do not prove the
behaviour. Capture a **before** reply through the live chat route (`scripts/nyx_chat_probe.py`),
deploy, then re-run the identical question. Report the pair, and — critically — check
whether the value the bot produced is actually absent from its evidence before calling the
before-answer a fabrication. An answer that cites a corpus page is sourced even with an
empty tool list (the page was prefetched); the finding is then about labelling, not truth.

## Listing versus status data

Keep authoritative listing data and fast status data as separate paths. The live webapp registry owns the complete server list, versions, addresses, and ports; a warm cached ping snapshot may serve quick per-turn player status. If the listing still returns a stale database projection, the deploy is incomplete even when status pings are correct.

## Failure interpretation

- A local readiness fixture passing while production readiness fails is an environment/preflight blocker, not candidate acceptance.
- A pending or failed remote check is not equivalent to a pass; wait only for a bounded status refresh, then report the exact state.
- A service that is active before deployment is baseline evidence only. It does not prove candidate bytes, readiness, or user-path behavior after the proposed update.
- Do not merge or deploy on a candidate whose review evidence covers an earlier SHA; every source or support-file repair creates a successor requiring fresh gates.
