# Live-mode bring-up

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

1. Generate Kraken API keys (read+trade, NOT withdraw) at `kraken.com/u/security/api`.
2. Write secret at mode 600: `install -m 600 /dev/null /root/.kraken/secret && printf '%s' 'SECRET' > /root/.kraken/secret`.
3. Edit `.env`: `KRAKEN_LIVE=1`, `KRAKEN_API_KEY=<key>`, `KRAKEN_API_SECRET_FILE=/root/.kraken/secret`.
4. Edit `config.yaml`: `mode: live`.
5. Pre-flight (all must pass):

```bash
systemctl is-active kraken-watcher                            # inactive — don't restart blind
grep -E '^mode:' /root/DEV/KrakenCLIAgent/config.yaml         # mode: live
grep -clE '^KRAKEN_LIVE=' /root/DEV/KrakenCLIAgent/.env       # 1
kraken auth show                                              # both fields populated
timeout 15 kraken auth test                                   # success
```

6. `systemctl restart kraken-watcher` + `journalctl -u kraken-watcher -f` for first tick.
