<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## scripts/kb_export_zip.sh

```bash
#!/usr/bin/env bash
# Export a knowledge corpus to a verified zip for an outside consumer.
#
#   kb_export_zip.sh <ssh-host> <remote-corpus-dir> <local-out.zip> [scope-note.txt]
#
# Stages: tar on the host -> transfer -> hash compare -> extract -> leak scan
#         (FATAL on credential shapes, informational on private addresses)
#         -> zip with the scope note inside -> unzip -tq -> print sha256.
# Read-only against the source corpus; the host tarball is removed after transfer.
set -euo pipefail

host="${1:?usage: kb_export_zip.sh <ssh-host> <remote-dir> <out.zip> [note.txt]}"
remote="${2:?remote corpus dir missing}"
out="${3:?local out zip missing}"
note="${4:-}"

base="$(basename "$remote")"
work="$(mktemp -d)"
remote_tar="/tmp/${base}-export.$$.tar.gz"
trap 'rm -rf "$work"' EXIT

# 1. archive on the host, transfer, prove the bytes arrived intact
ssh "$host" "cd '$(dirname "$remote")' && tar czf '$remote_tar' '$base'"
remote_hash="$(ssh "$host" "sha256sum '$remote_tar'" | awk '{print $1}')"
scp -q "$host:$remote_tar" "$work/export.tar.gz"
ssh "$host" "rm -f '$remote_tar'"
local_hash="$(sha256sum "$work/export.tar.gz" | awk '{print $1}')"
[ "$remote_hash" = "$local_hash" ] || { echo "TRANSFER_HASH_MISMATCH"; exit 3; }
echo "TRANSFER_HASH_OK $local_hash"

mkdir -p "$work/src"
tar xzf "$work/export.tar.gz" -C "$work/src"

# 2. leak scan, tier 1: precise credential shapes -> FATAL
cred_re='sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(discord|discordapp)\.com/api/webhooks/[0-9]{17,}'
if grep -rIlE "$cred_re" "$work/src"; then
  echo "LEAK_SCAN_FAILED: credential-shaped strings in the files above; refusing to package"
  exit 2
fi
echo "LEAK_SCAN_CLEAN(credentials)"

# 3. leak scan, tier 2: private addresses -> INFORMATIONAL only.
#    Version strings such as the-1.2-10.7.19.85.jar match the 10.x branch.
echo "--- private-address candidates (read the containing line before judging):"
grep -rIoE '\b(192\.168|172\.(1[6-9]|2[0-9]|3[01])|10)\.[0-9]{1,3}\.[0-9]{1,3}(\.[0-9]{1,3})?\b' "$work/src" || echo "(none)"

# 4. scope note INSIDE the tree, then exactly one zip (never re-zip afterwards)
if [ -n "$note" ]; then
  cp "$note" "$work/src/$base/KB-README.txt"
fi
rm -f "$out"
(cd "$work/src" && zip -qr "$out" "$base")

# 5. integrity evidence to quote in the report
unzip -tq "$out" && echo "ZIP_OK"
echo "entries: $(unzip -l "$out" | tail -1 | awk '{print $2}')"
sha256sum "$out"
```
