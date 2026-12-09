# Service restart discipline (operator-stated rule)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

After any backend change to a systemd-managed unit, **don't just say "restarted"** — produce evidence in chat. **No `sudo` prefix on any of these — Hermes runs as root:**
1. `systemctl restart <unit>`
2. `systemctl is-active <unit>` (must be `active`)
3. `systemctl show <unit> -p MainPID,NRestarts,ActiveEnterTimestamp --no-pager` (new PID, NRestarts=0)
4. `journalctl -u <unit> -n 20 --no-pager --since "30 seconds ago"` and grep for errors / startup banner
5. Report all of the above in the reply, not just "service is up."

This applies to `venary`, `vonai-gateway`, `tradurai-*`, `zenopay-*`.
