#!/bin/bash
# dm-diagnostic.sh — diagnose why Discord DMs are failing for an event-driven bot.
#
# Usage:
#   DISCORD_BOT_TOKEN=*** USER_ID=1234567890 bash dm-diagnostic.sh
#   # or rely on /root/.hermes/.env having DISCORD_BOT_TOKEN and DISCORD_DM_USER_ID
#
# Walks the canonical three-step check (bot identity → bot's guilds → target user
# membership in each guild) then attempts a real test DM. Output is safe to share —
# never echoes the bot token. See Rule 6 of event-driven-bot-signals.

set -euo pipefail

# Load env if not already exported
if [ -z "${DISCORD_BOT_TOKEN:-}" ] && [ -f /root/.hermes/.env ]; then
    set -a
    # shellcheck disable=SC1091
    source /root/.hermes/.env
    set +a
fi

TOK="${DISCORD_BOT_TOKEN:-}"
UID_TARGET="${USER_ID:-${DISCORD_DM_USER_ID:-}}"

if [ -z "$TOK" ]; then
    echo "FATAL: DISCORD_BOT_TOKEN not set. Export it or put it in /root/.hermes/.env." >&2
    exit 1
fi
if [ -z "$UID_TARGET" ]; then
    echo "FATAL: USER_ID (or DISCORD_DM_USER_ID) not set. Pass the target user ID." >&2
    exit 1
fi

API="https://discord.com/api/v10"
H_AUTH=(-H "Authorization: Bot $TOK")
H_JSON=(-H "Content-Type: application/json")

echo "==> Step 1: Bot identity (who am I authenticating as)"
ME_JSON=$(curl -fs "${H_AUTH[@]}" "$API/users/@me" || echo '{}')
echo "$ME_JSON" | python3 -c '
import json,sys
me=json.load(sys.stdin)
if not me: print("  FATAL: token rejected by Discord. Check DISCORD_BOT_TOKEN."); sys.exit(1)
print(f"  bot username: {me.get(\"username\")}")
print(f"  bot id:       {me.get(\"id\")}")
'

echo ""
echo "==> Step 2: Bot's guilds"
GUILDS_JSON=$(curl -fs "${H_AUTH[@]}" "$API/users/@me/guilds" || echo '[]')
echo "$GUILDS_JSON" | python3 -c '
import json,sys
gs=json.load(sys.stdin)
print(f"  bot is in {len(gs)} guild(s):")
for g in gs:
    print(f"    - {g[\"name\"]} (id={g[\"id\"]})")
if not gs:
    print("  FATAL: bot is in zero guilds. Invite it to a server first.")
    sys.exit(1)
'

echo ""
echo "==> Step 3: Is target user $UID_TARGET a member of any of those guilds?"
MUTUAL_FOUND=0
for GID in $(echo "$GUILDS_JSON" | python3 -c 'import json,sys; print(" ".join(g["id"] for g in json.load(sys.stdin)))'); do
    STATUS=$(curl -s -o /tmp/_member.json -w "%{http_code}" "${H_AUTH[@]}" "$API/guilds/$GID/members/$UID_TARGET")
    if [ "$STATUS" = "200" ]; then
        NICK=$(python3 -c 'import json; m=json.load(open("/tmp/_member.json")); print(m.get("nick") or (m.get("user") or {}).get("username") or "?")')
        echo "  ✅ MEMBER of guild $GID  (nick: $NICK)"
        MUTUAL_FOUND=1
    elif [ "$STATUS" = "404" ]; then
        echo "  ❌ not a member of $GID"
    else
        echo "  ⚠️  unexpected status $STATUS for $GID"
    fi
done
rm -f /tmp/_member.json

echo ""
if [ "$MUTUAL_FOUND" = "0" ]; then
    echo "==> DIAGNOSIS: No mutual guild. Invite the bot to a server the user is in."
    echo "    This is the LITERAL 50278 cause. DMs will fail until fixed."
    exit 2
fi

echo "==> Step 4: Mutual guild exists. Attempting a test DM..."
DM_JSON=$(curl -s -X POST "${H_AUTH[@]}" "${H_JSON[@]}" \
    -d "{\"recipient_id\":\"$UID_TARGET\"}" "$API/users/@me/channels")
DM_ID=$(echo "$DM_JSON" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("id",""))')
if [ -z "$DM_ID" ]; then
    echo "  FATAL: could not open DM channel. Response:"
    echo "$DM_JSON" | python3 -m json.tool | head -20
    exit 3
fi
echo "  DM channel opened: $DM_ID"

SEND_STATUS=$(curl -s -o /tmp/_send.json -w "%{http_code}" -X POST "${H_AUTH[@]}" "${H_JSON[@]}" \
    -d '{"content":"✅ DM diagnostic — if you see this, DMs are flowing."}' \
    "$API/channels/$DM_ID/messages")
case "$SEND_STATUS" in
    200|201)
        echo "  ✅ TEST DM DELIVERED. DMs are working."
        ;;
    403)
        BODY=$(cat /tmp/_send.json)
        CODE=$(echo "$BODY" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("code"))' 2>/dev/null || echo "?")
        echo "  ❌ 403 from Discord. Error body:"
        echo "$BODY" | python3 -m json.tool
        if [ "$CODE" = "50278" ]; then
            echo ""
            echo "==> DIAGNOSIS: Mutual guild exists but DM rejected with 50278."
            echo "    This is the MISLEADING variant — the literal 'no mutual guilds'"
            echo "    message is WRONG. Real cause: target user has per-server DM privacy"
            echo "    OFF in their Discord client."
            echo ""
            echo "    Tell the user:"
            echo "      Right-click the server icon → Privacy Settings → 'Direct Messages' → ON"
            echo "      or globally: User Settings → Content & Social → 'Allow DMs from server members' → ON"
            echo ""
            echo "    Once they toggle it, the very next send will work (no restart needed"
            echo "    if your notifier re-resolves DM channel per send)."
        fi
        ;;
    *)
        echo "  ⚠️  Unexpected status $SEND_STATUS. Body:"
        cat /tmp/_send.json | python3 -m json.tool | head -20
        ;;
esac
rm -f /tmp/_send.json
