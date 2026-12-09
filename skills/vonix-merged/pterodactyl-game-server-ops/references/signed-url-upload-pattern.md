# Pterodactyl Signed-URL Upload Pattern (sub-1GB only)

Use ONLY for delta uploads under 1024MB. For full modpack tarballs, SFTP is the canonical path — see SKILL.md Step 6a.

## Pattern

```bash
#!/bin/bash
set -euo pipefail
set -a; . /root/.hermes/.env; set +a
SID="<sid>"; FILE="<absolute-path-to-tarball-or-jar>"; DEST_DIR="%2Fmods"   # URL-encoded
BASE="${PTERODACTYL_PANEL_URL%/}/api/client/servers/${SID}"
AUTH="Authorization: Bearer ${PTERODACTYL_CLIENT_API_KEY}"
URL=$(curl -sS -H "$AUTH" -H "Accept: application/json" "${BASE}/files/upload" \
      | python3 -c "import sys,json; print(json.load(sys.stdin)['attributes']['url'])")
curl -sS -X POST "${URL}&directory=${DEST_DIR}" -F "files=@${FILE}" -w "\nHTTP %{http_code}\n"
```

## Key constraints

- **Hard cap 1024MB.** HTTP 400 above. Don't try to chunk for modpacks — SFTP exists for this.
- **Signed URL never crosses agent context.** The `curl ... | python3 ...` pattern mints + uses + discards the URL inside the script. If the agent quotes the URL on its own command line, modern LLM redaction will elide opaque token portions (`?token=eyJ0eX...XXXX`) and the upload will silently 404.
- **`&directory=` is URL-encoded** appended to the existing query string, NOT a separate parameter. Do not pass `directory` through httpx/requests `params=`; that re-encodes the signed JWT (`/` → `%2F`, `=` → `%3D`) and Wings returns HTTP 500.
- **Do not send panel `Authorization` or `Content-Type: application/json` on the Wings POST.** The signed URL is the auth. Extra JSON content-type also strips the multipart boundary.
- **Send bytes with Content-Length**, not an unconsumed file stream. The working curl path is `-F files=@FILE`.
- **20-minute URL expiry.** Re-mint on retry; don't cache.

## When this fails

- HTTP 400 + "larger than the maximum file upload size of 1024 MB" → file too big, pivot to SFTP.
- HTTP 500 + DaemonConnectionException → wings node transient. Retry in 30s; consider a different sid on a different wings node.
- HTTP 404 → URL token redacted by agent context. Re-mint via fresh script invocation, don't reuse.
