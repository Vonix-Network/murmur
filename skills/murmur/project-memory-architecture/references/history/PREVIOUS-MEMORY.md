Hosts: `ssh vonix`=162.35.98.134=prod, 1.6GB RAM (venary, Nyx, HyAtlas); `ssh webserver`=65.75.200.189 DECOMMISSIONED, unreachable — never route work there. Current box=`cacheos` CachyOS laptop 192.168.0.103, native Linux NOT Windows/WSL (no /mnt/c, no C:\ paths).
§
Host/service/project facts live in their owning skills (`project-locations`, `vonix-network`, `nyx-management`, `aetherbound-live-ops`, `hyatlas-memory-setup`) — load the skill; keep MEMORY small.
§
Owner delegation default: DeepSeek V4.1 Flash via g0i_openai with MAX reasoning unless told otherwise. SOL questions-only; AGY=vision.
§
Secrets: keys inline in config.yaml — read NAMES only; /etc/venary.env 600 root. Vonix repos PRIVATE — authenticated API only.
§
Alert rule: lead the FINAL message with the alert (`# Header` then `## summary`); never bury a security/outage notice.
§
Owner maxim: never assume, always verify — authoritative source not cache; prove liveness by service state, not a doc or prior report.
§
Owner rules: end with cleanup pass + removal report; long work DETACHED (systemd-run/nohup), never foreground; terminal HEADLESS — no popups on his screen.
§
Delegated work uses steerable, nonblocking terminals. Long CLI agents: detached PID/lease ownership, watchdogs, atomic progress, status-only polling; no wall-clock timeouts; preserve active runs unless authorized to stop.
§
Owner: one canonical checkout/project; Git checkpoints; MC runtimes in /tmp. IoB at 1.0.3; next fix 1.0.4.
§
Vonix boundary: one canonical folder+lineage per project (Home/Venary/Social separate); never merge or edit sibling/historical trees.
§
NFS /mnt/vonix-storage=Vonix archive (10.77.77.2 wg-vstor); never scp bulk. Keep /root/DEV & /var/www local. Delegation max 3 concurrent.
§
Viscord canonical=/root/work/viscord-canonical; -5.0.0-hf orphaned, never git-edit.
§
Oro skills merged Venix 2026-10-26 (251→335, PASS). Merge keys on frontmatter name not dir; pipeline `scripts/skill-build-merged.sh`; record `plans/skill-merge-20261026.md`. `hermes profile export` is NOT restore-capable — use `scripts/profile-backup.sh` (cron c1cc2d050b3f).