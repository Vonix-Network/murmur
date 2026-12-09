#!/bin/bash
# Test + put a modpack tarball via Pterodactyl SFTP.
#
# Usage: ./sftp_deploy.sh <key-path> <user>.<sid> <node>.thegamehosting.com <local-tarball> <remote-path>
# Example:
#   ./sftp_deploy.sh /root/.ssh/ptero_ftb_architects_ed25519 \
#       jkggeawt.9d78d4e1 us24.thegamehosting.com \
#       /root/staging/ftb-architects-exodus/architects-deploy.tar.gz \
#       /architects-deploy.tar.gz
#
# Pterodactyl SFTP only allows the `sftp` subsystem — `ssh ... 'cmd'` will fail
# with "exec request failed on channel 0". This script uses sftp batch mode.

set -euo pipefail

if [ $# -ne 5 ]; then
  echo "Usage: $0 <key-path> <user>.<sid> <node> <local-file> <remote-path>"
  exit 1
fi

KEY="$1"
SFTP_USER="$2"
NODE="$3"
LOCAL="$4"
REMOTE="$5"

[ -f "$KEY" ] || { echo "[FAIL] Key not found at $KEY"; exit 2; }
[ -f "$LOCAL" ] || { echo "[FAIL] Local file not found: $LOCAL"; exit 3; }

echo "[1/2] Testing SFTP connection..."
echo -e "pwd\nbye" | sftp -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=accept-new -P 2022 \
  "${SFTP_USER}@${NODE}" >/dev/null 2>&1 \
  || { echo "[FAIL] SFTP connection failed. Check key is in panel + user is correct."; exit 4; }
echo "[OK] SFTP reachable."

SIZE=$(du -h "$LOCAL" | awk '{print $1}')
echo "[2/2] Uploading $SIZE — $LOCAL → $REMOTE ..."
echo "put $LOCAL $REMOTE" | sftp -i "$KEY" -o BatchMode=yes -P 2022 "${SFTP_USER}@${NODE}"
echo "[OK] Upload complete."
echo
echo "Next: mcp_pterodactyl_decompress_file(server_id=<sid>, root=\"/\", file=\"$(basename $REMOTE)\")"
