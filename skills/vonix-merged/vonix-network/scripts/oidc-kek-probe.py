#!/usr/bin/env python3
"""Which local secret still decrypts the stored OIDC signing key?

Usage:
    psql ... -Atc "select private_key_enc from oauth_jwks
                   where retired_at is null
                   order by created_at desc limit 1" > /tmp/ct.b64
    python3 oidc-kek-probe.py /tmp/ct.b64 [extra env-or-json files ...]

Prints the path of the first secret that decrypts the envelope, or NO MATCH and
exits 1. It never prints, logs or writes a secret value -- only a filename --
and it does not touch the database; the caller supplies the ciphertext.
Delete the ciphertext file when done: it is key material, not a public key.

KEK precedence mirrored from server/modules/auth/oidc/keys.js:
    Config('oidc.kek')  ->  env OIDC_KEK  ->  sha256('oidc-kek-fallback:' + JWT_SECRET)
Envelope: AES-256-GCM under scrypt(KEK, b'oidc-jwks-v1', 32), packed
    v1 | iv(12) | tag(16) | ciphertext   as base64.

A match means the key survived that secret and no rotation is needed. NO MATCH
means the key is unrecoverable: rotate, with owner authority, and keep the old
public JWK published through the grace window.
"""
import base64
import glob
import hashlib
import json
import os
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SALT = b"oidc-jwks-v1"
DEFAULT_GLOBS = [
    "/etc/venary.env",
    "/etc/venary.env.*",
    "/root/nyx-backups/*/venary.env*",
    "/root/db-rotate-*/venary.env",
    "/var/www/VenaryService/data/config*.json*",
]


def parse_env(path):
    out = {}
    try:
        with open(path, errors="replace") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                if line.startswith("export "):
                    line = line[7:]
                key, val = line.split("=", 1)
                val = val.strip()
                if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                    val = val[1:-1]
                out[key.strip()] = val
    except OSError:
        return None
    return out


def candidates(files):
    """Yield (label, kek) for every secret a key could plausibly have used."""
    for path in files:
        if path.endswith(".json") or ".json." in os.path.basename(path):
            try:
                doc = json.load(open(path, errors="replace"))
            except Exception:
                continue
            jwt = doc.get("jwtSecret")
            if isinstance(jwt, str) and jwt:
                yield path + " [json jwtSecret raw]", jwt
                yield path + " [json jwtSecret fallback]", _fallback(jwt)
            continue

        env = parse_env(path)
        if not env:
            continue
        if env.get("OIDC_KEK"):
            yield path + " [OIDC_KEK]", env["OIDC_KEK"]
        if env.get("JWT_SECRET"):
            yield path + " [JWT_SECRET fallback]", _fallback(env["JWT_SECRET"])


def _fallback(jwt):
    return hashlib.sha256(("oidc-kek-fallback:" + jwt).encode()).hexdigest()


def try_open(kek, blob):
    if not blob or blob[0] != 1 or len(blob) < 29:
        return False
    key = hashlib.scrypt(kek.encode(), salt=SALT, n=16384, r=8, p=1, dklen=32)
    iv, tag, ct = blob[1:13], blob[13:29], blob[29:]
    try:
        return AESGCM(key).decrypt(iv, ct + tag, None).startswith(b"-----BEGIN")
    except Exception:
        return False


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip())
        return 2

    blob = base64.b64decode(open(argv[1]).read().strip())
    files = []
    for pat in DEFAULT_GLOBS:
        files.extend(p for p in sorted(glob.glob(pat)) if os.path.isfile(p))
    files.extend(p for p in argv[2:] if os.path.isfile(p))

    seen = set()
    for label, kek in candidates(files):
        if label in seen:
            continue
        seen.add(label)
        if try_open(kek, blob):
            print("MATCH " + label)
            return 0

    print("NO MATCH (%d candidate secrets tried)" % len(seen))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
