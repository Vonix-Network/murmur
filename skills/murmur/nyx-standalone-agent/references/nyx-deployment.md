# Nyx deployment: hosts, IDs, and the deploy procedure

The project-specific facts for this bot. General GitHub and Discord procedure
lives in the `github-repo-management` and `discord-management` skills — do not
duplicate it here.

## Identity

| Thing | Value |
|---|---|
| Local source | `/home/pargon/vonix-mc/nyx` (WSL workstation; absent on the Hermes box — do not treat that as a missing repo) |
| Deployed | `/opt/nyx` on host `vonix` |
| Unit | `nyx.service` |
| Repo | `Vonix-Network/Nyx` (private) |
| Discord app | NyxChan `1517994451694260428` |
| Guild | Vonix Community `1556813047048314940` |
| Channel | `#🤖┃ask-nyx` `1559462663715553361` — the ONLY channel it answers in |
| Ticket channel | `#🎫┃open-ticket` `1557239992680710262` |
| Model | **Do not pin it in this table.** Read `agent.model` out of `/opt/nyx/etc/nyx.yaml` and confirm against the newest `worker ready: … model=<id>` line from the log. The route changes by owner decision, so a value written here goes stale silently and contradicts the live service. |

Note: `VenixAgent` (`1517591548894646302`) is a DIFFERENT bot — it owns
`#orchestrator-ai` and is the usual poster in `#announcements`. NyxChan has no
`SEND_MESSAGES` in `#announcements` (verified `403`), so announcements go out as
VenixAgent. Do not confuse the two.

## Deploy

```bash
# Ship file-by-file. A single large scp can half-fail on a loaded host, and a
# `set -e` chain stops silently — read back what landed.
for f in <changed files>; do
  scp -o BatchMode=yes -o ConnectTimeout=30 "$f" "vonix:/opt/nyx/$f"
done
ssh vonix 'chown root:root <files>; chmod 644 <files>'
ssh vonix 'systemctl restart nyx.service; systemctl is-active nyx.service'
```

Always re-run the affected test ON THE SERVER against the deployed tree, then
read back the state (`systemctl is-active`, the log's tools/READY lines).

### Known deploy pitfalls

- `docs/SOUL.md` must be readable by the service user or the unit refuses to start.
- The vendored codex binary must be executable (`*/vendor/*/bin/*` → 0755).
- `MemoryDenyWriteExecute=true` crashes Node's V8 JIT — it must not be set.
- Secrets live in `/etc/nyx.env` (600, root) and must NOT be readable by the
  service user. Verify with `sudo -u nyx test -r /etc/nyx.env`.

## Split-host voice sidecars

Use this procedure when the Discord gateway remains on the VPS while TTS/STT and
voice transport run on a workstation. The transport is a prerequisite, not a
substitute for an authenticated voice-session test.

1. **Reconcile live state before changing it.** Read the active gateway unit and
   live config, print env-file names only, check secret-file modes, and attribute
   every relevant listener:

   ```bash
   systemctl cat nyx.service
   systemctl show nyx.service -p EnvironmentFiles --value
   grep -oE '^[A-Za-z0-9_]+' <voice-env-file> | sort -u
   stat -c '%a %U:%G %n' <voice-env-file>
   ss -ltnp 'sport = :8082'
   ps -eo pid,ppid,user,stat,comm
   ```

   Do not print full process arguments during credential triage: launch contexts
   can contain secrets. Preserve an unmanaged helper until explicit owner stop
   authority exists; after authority, stop the exact helper/launcher PIDs and
   verify the listener is gone before handing the port to systemd.

2. **Build WireGuard without exposing private keys.** Ensure `wireguard-tools`
   exists on both hosts, create `/etc/wireguard` mode `0700`, and generate each
   host's keypair inside a root-only shell:

   ```bash
   sudo install -d -o root -g root -m 0700 /etc/wireguard
   sudo sh -c 'umask 077; wg genkey > /etc/wireguard/wg0.key; wg pubkey < /etc/wireguard/wg0.key > /etc/wireguard/wg0.pub; chmod 600 /etc/wireguard/wg0.key; chmod 644 /etc/wireguard/wg0.pub'
   ```

   Write `wg0.conf` with a root-only script that reads the private-key file
   internally; never put the private key in chat, shell history, a command-line
   argument, or a diagnostic. Use the documented host addresses, a VPS endpoint,
   `/32` peer `AllowedIPs`, and a source-restricted UDP `51820` firewall rule.
   Start the VPS peer first, then the workstation:

   ```bash
   sudo systemctl enable --now wg-quick@wg0.service
   sudo wg show wg0 latest-handshakes | awk '{print "handshake_epoch=" $2}'
   ping -c 3 <peer-wireguard-ip>
   ```

   Require a current handshake and bidirectional ping before changing the
   application route. Treat a `wg-quick` oneshot with an active interface as
   healthy only after checking the interface and handshake, not its `SubState`
   alone. Re-check source-restricted firewall rules if the workstation's NAT
   address changes.

3. **Separate host-specific voice config.** On the workstation, bind the sidecar
   to its WireGuard address, point its control URL at the VPS WireGuard address,
   and keep Kokoro on local loopback. On the VPS, set only the gateway's
   `voice.sidecar_url` to the workstation WireGuard URL; do not use the VPS
   loopback placeholder as a permanent route. Take a root-owned remote config
   pre-image before the edit, restart the gateway, and read back the exact route,
   `is-active`, `is-enabled`, and `NRestarts=0`.

4. **Own the local TTS port deliberately.** If a worker-scoped helper owns the
   Kokoro port, inspect its cgroup and health first. Use a runtime-only systemd
   drop-in on a temporary loopback port to exercise the hardened unit without
   taking the live port. After explicit stop authority, stop the exact legacy
   helper, start the installed unit, and verify both `/healthz` and a real
   `/speak` payload (WAV format, sample rate, nonzero frames). Remove the
   temporary drop-in and prove it is absent; verify the live listener's PID and
   cgroup belong to systemd.

5. **Keep the credential gate closed.** The voice env file must be mode `0600`
   and contain fresh `NYX_VOICE_SECRET`, `NYX_CONTROL_KEY`, and STT-provider key
   values installed through a protected route. Never copy a value from an
   exposed process or old host. A start that reports a missing provider key is a
   useful fail-closed result; stop and disable the voice unit again, and do not
   claim the VC path is live until the sidecar binds, authenticates a VPS
   handoff, completes STT/chat/TTS, and leaves no persisted audio artifacts.

## Repo currency

The repo drifted within minutes of the first push. Keep it current with
`bin/sync-repo.sh` (gates → secret audit → commit → push → remote verification;
`--check` for a read-only drift report). The general method, including the
dead-code test trap that let a broken test get pushed, is in
`github-repo-management/references/repo-sync-and-currency.md`.

**Assume the repo lags production, and measure it rather than assuming.** One
audit found the GitHub tree holding 17 Python files / 6,607 lines against 21
files / 8,627 lines running on the box: four modules (`guard/scope.py`,
`keypool.py`, `paste.py`, `compress.py`), the ~700-line `bin/nyx-control.py`
control plane, both SOUL surface overlays, and 19 test files existed ONLY on the
deployed tree. A clone of the repo would not rebuild the running service. So:

- Answer "what does the code do" from `/opt/nyx`, and state which tree you read.
- Never infer a capability's absence from the repo — a module missing from the
  mirror may be live and load-bearing.

Snapshot both and diff before reporting drift, so the claim has numbers:

```bash
rsync -a --exclude node_modules --exclude __pycache__ --exclude '*.pyc' \
  -e "ssh -o BatchMode=yes" root@<prod>:/opt/nyx/ ./nyx-live/
git clone --depth 1 "https://$(gh auth token)@github.com/Vonix-Network/Nyx.git" nyx-gh
diff -rq --exclude .git nyx-gh nyx-live | wc -l     # path-level drift count
for f in nyx/pipeline.py nyx/llm.py bin/gateway.mjs; do
  printf '%s %s -> %s lines\n' "$f" "$(wc -l < nyx-gh/$f)" "$(wc -l < nyx-live/$f)"
done
```

**`/opt/nyx` has no `.git`, so the deployed tree is not diffable or revertible
by itself.** That is why the drift count, not a commit log, is the evidence.
Scan the exported tree for credential values before sharing or pushing it
(`grep -rlE 'sk-[A-Za-z0-9]{24,}' <tree>`, plus a `find` for `.env`/`*.key`) —
config is designed to hold env-var NAMES only, so a hit is a real finding.

**Confirm the bytes you read are the bytes that RUN.** A deploy, a hot edit, or a
half-finished `scp` can leave source newer than the process; then the tree is the
*intended* code and the process is serving something older:

```bash
ps -o lstart= -p $(systemctl show nyx -p ExecMainPID --value)   # process start
find /opt/nyx -path '*/node_modules' -prune -o -name '*.py' \
     -newermt '<that start time>' -print                        # newer-than-process
```

An empty second list is the only state in which "I read the latest code, and it
is what is running" is true. A newest-mtime a second or two before the start time
is consistent (the unit restarted right after the copy). Scope the claim
per-process: `nyx.service` and `nyx-control.service` start independently and can
be on different bytes.

**A "push did not land" failure is not always a failed push.** The remote check
used `gh api repos/<repo>/commits/main`, which is **eventually consistent**: read
immediately after a push it can return the PREVIOUS commit, so the script declared
failure for a push that had landed. The check now polls before failing. When you
see this, verify independently before re-pushing —
`git ls-remote origin HEAD` and `gh api repos/<repo>/commits/main` after a few
seconds — and never re-push blind on a single read.

**Confirm the deploy actually changed the model.** After a model switch the log
tells you what is really loaded:

```bash
ssh vonix 'grep -a "worker ready" /var/log/nyx/gateway.log | tail -1'
```

That line carries `model=<id>`. A stale `model=` means the restart did not pick up
the new `etc/nyx.yaml`, which is exactly what a HALF-deploy looks like.

## Testing a probe or a model on the box

**Do not inline a Python heredoc inside an `ssh '...'` command.** Quoting inside
the f-string/brace syntax produces `bash: syntax error near unexpected token '('`
and the failure looks like a code error when it is a shell error. Write the probe
to a file, `scp` it, and run it:

```bash
scp -q probe.py vonix:/root/ && \
  ssh vonix 'cd /opt/nyx && set -a && . /etc/nyx.env && set +a && \
             timeout 520 python3 /root/probe.py'
```

Also: `Outcome` exposes `reply`, `tool_calls`, `tokens`, `elapsed_s`, `reason`.
There is no `text` or `tools_used` — using them raises `AttributeError` after the
turn has already been served.

## Changing the model

The model id appears in **two** places in `etc/nyx.yaml`: `agent.model` and
`provider.allowed_model_ids`. Change both together. The allowlist is the real
boundary — update only the model and readiness refuses to start. Confirm the id
exists first:

```bash
curl -s https://api.g0i.ai/v1/models -H "Authorization: Bearer $G0I_API_KEY" \
  | python3 -c 'import json,sys; print([m["id"] for m in json.load(sys.stdin)["data"]])'
```

**Pricing and capability are per-model and returned by that endpoint**
(`pricing.input_per_million`, `context_length`, `max_output_tokens`). Read them
rather than assuming a smaller/faster model is cheaper: measured, `claude-haiku-5-5`
was cheaper per input token than `glm-5.3-flash` but consumed **1.72x the tokens**
for the same work, making it ~18% MORE expensive per answer. Cost per token is not
cost per answer — compare total tokens on a real question.

Benchmark a candidate on the REAL pipeline, not a simplified loop. A hand-rolled
loop without the wind-down instruction made BOTH models exhaust the round budget
on the hard question, which measured the harness rather than the models.

**Check persona hold on any candidate.** Asked "who are you?", both
`glm-5.3-flash` (*"I'm GLM… trained by Z.ai"*) and `claude-haiku-5-5` (*"I'm
Claude… made by Anthropic"*) announced their vendor instead of the Nyx persona.
Neither holds it unprompted, so this is a policy-side fix, not a reason to pick
one model over the other.

**Verify cited content before trusting a benchmark.** On one question the two
models gave contradictory specifics, and the wiki settled it: one model cited an
item absent from the wiki (0 pages), the other a documented one. Score grounding
against the wiki, not against fluency.

## Host note

This VPS is small (1 vCPU / 1.6 GB). It has been observed at load average 27
with 6 processes in D-state, during which SSH accepts connections but no service
completes a handshake. If `ssh vonix` stalls mid-deploy, retry with backoff
before concluding the host is down — and be aware that an interrupted `scp`
sequence can leave a partial deploy. Always read back.
