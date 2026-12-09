#!/bin/bash
# Generate a per-server Ed25519 SSH key for Pterodactyl SFTP access.
#
# Usage: ./generate_sftp_key.sh <pack-shortname> <sid>
# Example: ./generate_sftp_key.sh ftb_architects 9d78d4e1
#
# Outputs:
#   /root/.ssh/ptero_<pack-shortname>_ed25519       (private, mode 600)
#   /root/.ssh/ptero_<pack-shortname>_ed25519.pub   (public, mode 644)
#
# Then ask the user to paste the .pub line into the TGH panel:
#   Panel → top-right account icon → SSH Keys → Add SSH Key.
# Ask for their panel username (the part before `.<sid>` in the SFTP user format).
#
# The pub key is safe to share publicly. Only the private key proves identity.

set -euo pipefail

if [ $# -ne 2 ]; then
  echo "Usage: $0 <pack-shortname> <sid>"
  echo "Example: $0 ftb_architects 9d78d4e1"
  exit 1
fi

PACK="$1"
SID="$2"
KEY="/root/.ssh/ptero_${PACK}_ed25519"

mkdir -p /root/.ssh && chmod 700 /root/.ssh

if [ -f "$KEY" ]; then
  echo "[SKIP] Key already exists at $KEY"
else
  ssh-keygen -t ed25519 -N '' \
    -C "hermes@servercheap pterodactyl-sftp ${SID}" \
    -f "$KEY" >/dev/null 2>&1
  echo "[OK] Generated $KEY"
fi

echo
echo "=== PASTE THIS INTO TGH PANEL → SSH Keys ==="
cat "${KEY}.pub"
echo "==========================================="
echo
echo "Then ask the user for their panel username (the part before '.${SID}' in the SFTP user format)."
echo "Test the connection with:"
echo
echo "  echo -e 'pwd\\nls -la /\\nbye' | sftp -i ${KEY} -o BatchMode=yes -P 2022 <user>.${SID}@<node>.thegamehosting.com"
