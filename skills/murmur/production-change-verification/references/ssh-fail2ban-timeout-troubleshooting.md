# SSH timeout and Fail2ban/UFW remediation

Use this reference when an operator reports an SSH timeout after an address was supposedly unbanned or allowlisted. The central trap is confusing the **destination/server address** with the **source/client address** that Fail2ban evaluates.

## Evidence contract

- Treat a user-supplied IP as an untrusted role label until it is compared with the host's live addresses and the client's actual public source address.
- `ignoreip` matches source addresses in a jail. Allowlisting the server's own destination IP does not unblock a remote SSH client.
- A green Fail2ban service, a listening socket, or an HTTP 200 does not prove the user's SSH path. Require a live TCP/listener check, firewall evidence, and (when the attempt reaches the host) SSH/UFW evidence.
- Never read or print credentials, private keys, environment values, or raw credential-bearing logs. Redact unrelated IPs and usernames in reports.

## Read-only triage order

1. **Identify the host and the claimed address.** Record `hostname`, `ip -4 -brief addr`, and routes. Compare the claimed IP with the host's addresses before changing a jail.
2. **Resolve the exact name the operator uses.** Query A/AAAA records with `getent ahosts <host>` or `dig +short A/AAAA <host>`. A hostname that resolves to this host still does not prove that SSH is permitted; test the exact SSH port separately.
3. **Prove the local SSH path.** Inspect `ss -ltnp` and `sshd -T` for the configured port and bind addresses. A normal direct setup should show TCP/22 on `0.0.0.0` and/or `[::]`; do not infer the port from a web service.
4. **Inspect Fail2ban and the host firewall.** Read `fail2ban-client status sshd`, `fail2ban-client get sshd ignoreip`, `fail2ban-client get sshd banned <candidate-ip>`, `ufw status numbered`, and `systemctl is-active fail2ban ssh ufw`. For nftables-backed hosts, use a read-only ruleset query and filter only the SSH port/source-relevant rules.
5. **Correlate the attempted path.** Check a bounded recent window of SSH journal entries and UFW logs for TCP destination port 22. If the claimed client address is absent from both and there is no SSH connection event, do **not** broaden an allowlist: the client may be using a different egress IP, the hostname/port may be wrong, or an upstream provider/security-group firewall may be dropping the connection.
6. **Obtain the actual client source address.** Ask the operator to run `curl -4 https://api.ipify.org` on the machine initiating SSH and provide only the resulting IP. Also confirm whether they connect directly to `<host>:22` or through a hostname. Do not use the destination/server IP as a substitute.

## Scoped remediation when the actual client is banned

1. Re-run live status immediately before mutation. Confirm the actual source appears in the `sshd` banned list or in the Fail2ban-managed UFW reject rule. If not, stop and investigate the next layer instead of adding an arbitrary exception.
2. Build a successor candidate that preserves all existing SSH allowlist entries and adds only the verified client address:

   ```ini
   [sshd]
   ignoreip = <existing-operator-addresses> <verified-client-address>
   ```

   Keep the override limited to `[sshd]`; do not put a management address in `[DEFAULT]` or the nginx jails unless that broader scope is separately required and authorized.
3. Pin the successor candidate and its SHA-256. Record the predecessor hash, exact production path, allowed/denied effects, and rollback path. Keep a root-owned mode-0644 predecessor backup before replacement.
4. Replace the one override atomically (staged file in the same directory, then atomic rename), run `fail2ban-client -t`, and reload only the `sshd` jail. Do not restart SSH or reload every jail for an allowlist-only repair.
5. Remove the active ban through Fail2ban's jail action: `fail2ban-client set sshd unbanip <verified-client-address>`. Do not hand-edit UFW's Fail2ban rule unless the action is demonstrably stale and a separate firewall repair is authorized.
6. If syntax, reload, or unban fails, restore the predecessor atomically and reload the predecessor configuration. Never leave a changed file unverified while reporting success.

## Fresh post-change gates

All gates must target the successor hash, not the earlier candidate:

- candidate and deployed SHA-256 match the successor pin;
- deployed file is root-owned, mode `0644`, and contains only the intended `[sshd]`/`ignoreip` directives;
- `fail2ban-client -t` passes;
- `fail2ban-client get sshd ignoreip` contains every intended operator/client address;
- `fail2ban-client get sshd banned <each-target>` returns `0`, and the live `sshd` banned list omits them;
- `ufw status` has TCP/22 allowed and no reject rule for the verified client;
- `fail2ban`, `ssh`, and `ufw` remain active; `sshd` remains an active jail;
- nginx jails remain active and unchanged; the override contains no SSH authentication directives;
- the predecessor backup hash matches the predecessor pin and the successor records the predecessor relationship;
- an independent read-only verifier accepts the exact successor after fresh gates.

## Verifier boundary for live hosts

A standard model sandbox may be unable to reach host-only resources such as `/run/fail2ban/fail2ban.sock` or the systemd bus. That is a **blocked live gate**, not a verdict. Do not replace it with parent-owned checks or stale observations. If an approved direct-host verifier route is available, bind it to the exact successor, require an explicit read-only command contract, prohibit mutation/restart/firewall operations, inspect the execution transcript for read-only compliance, and still re-run the parent’s deterministic gates independently. If no approved live-host verifier is available, stop with no acceptance.

## Common false fixes

- Allowlisting the server's destination address instead of the client's source address.
- Treating HTTP/HTTPS reachability as SSH reachability.
- Adding a broad `[DEFAULT] ignoreip` entry when only SSH access is needed.
- Deleting a UFW rule manually without fixing the persistent Fail2ban configuration.
- Reloading all jails or restarting SSH when a scoped `sshd` reload is sufficient.
- Accepting a successful unban command without checking the effective ignore list, live banned list, and UFW rule.
- Treating “no SSH log line” as proof that authentication failed; for a timeout it often means the packet never reached the host.
