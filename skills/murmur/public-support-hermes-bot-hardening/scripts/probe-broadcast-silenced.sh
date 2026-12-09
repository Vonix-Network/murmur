#!/usr/bin/env bash
# Probe whether the gateway is configured to stay silent on restart.
# Exits 0 if all silent-restart guardrails are in place, 1 otherwise.
#
# Runs standalone; safe on any Hermes deployment. Point HERMES_HOME (or
# the first arg) at the target profile; defaults to the VeltSupport
# reference layout.

set -euo pipefail

HERMES_HOME="${1:-${HERMES_HOME:-/opt/veltsupport/hermes_home}}"
CONFIG="$HERMES_HOME/config.yaml"
LOG="$HERMES_HOME/logs/gateway.log"

if [[ ! -f "$CONFIG" ]]; then
    echo "ERROR: config.yaml not found at $CONFIG"
    exit 2
fi

python3 - "$CONFIG" <<'PY'
import sys, yaml
path = sys.argv[1]
with open(path) as fh:
    cfg = yaml.safe_load(fh) or {}
disc = cfg.get("gateway", {}).get("platforms", {}).get("discord", {}) or {}
extra = disc.get("extra", {}) or {}

# Both places to be safe — different Hermes versions read different keys
grn_top   = disc.get("gateway_restart_notification")
grn_extra = extra.get("gateway_restart_notification")
slash     = extra.get("slash_commands")

failures = []
if grn_top is not False:
    failures.append(f"gateway.platforms.discord.gateway_restart_notification={grn_top!r} (want False)")
if grn_extra is not False:
    failures.append(f"gateway.platforms.discord.extra.gateway_restart_notification={grn_extra!r} (want False)")
if slash is not False:
    failures.append(f"gateway.platforms.discord.extra.slash_commands={slash!r} (want False for public bot)")

if failures:
    print("FAIL — silent-restart guardrails missing:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print("PASS — silent-restart guardrails in place.")
PY

# Bonus: scan recent gateway.log for actual broadcast emissions
if [[ -f "$LOG" ]]; then
    RECENT=$(tail -n 500 "$LOG" | \
        grep -iE "back online|now online|Sent.*home channel|shutdown notification" \
        || true)
    if [[ -n "$RECENT" ]]; then
        echo ""
        echo "WARN — recent gateway.log still shows broadcast lines:"
        echo "$RECENT" | tail -5
        echo ""
        echo "  If these are older than the last restart, they're from the"
        echo "  PREVIOUS process leaving with its OLD in-memory config."
        echo "  Confirm silence with a second restart before declaring victory."
    fi
fi
