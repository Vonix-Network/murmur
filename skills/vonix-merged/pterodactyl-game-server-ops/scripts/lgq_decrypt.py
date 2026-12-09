#!/usr/bin/env python3
"""Decrypt Linggango "LGQ1:" FTB-Quests payloads (linggango_tweaks QuestCrypt).

Why: every file under config/ftbquests/ is a single line `LGQ1:<base64>` of an
encrypted SNBT blob. Sizes and bytes differ between any two packs/servers even
when the quest content is IDENTICAL, because each write uses a fresh random
nonce. Byte- or size-comparison therefore cannot tell you whether quests changed.
This script decrypts both sides so the comparison becomes real.

Format: base64( nonce[12] || ciphertext || tag[16] )
  KEY     = SHA-256( seedBytes ), seed = 4 big-endian int32
  MAC_KEY = SHA-256( KEY || b"mac" )
  tag     = HMAC-SHA256( MAC_KEY, nonce || ciphertext )[:16]
  stream  = HMAC-SHA256( KEY, nonce || counter_u32be(0,1,2,...) ), concatenated
  plain   = ciphertext XOR stream

Usage:
  python3 lgq_decrypt.py <live_ftbquests_dir> <pack_ftbquests_dir>
Exit 0 = every shared file decrypts identically; 1 = real content differences.

The HMAC tag verifies independently of the keystream, so a successful decrypt
proves the key derivation is right even before you look at the plaintext.
"""
import base64
import hashlib
import hmac
import os
import sys

SEED = [1281839467, 564654861, -1640531527, 2135587861]
NONCE_LEN = 12
TAG_LEN = 16
MAGIC = b'LGQ1:'


def _seed_bytes():
    return b''.join((v & 0xFFFFFFFF).to_bytes(4, 'big') for v in SEED)


KEY = hashlib.sha256(_seed_bytes()).digest()
MAC_KEY = hashlib.sha256(KEY + b'mac').digest()


def keystream(nonce, n):
    out = bytearray()
    counter = 0
    while len(out) < n:
        out += hmac.new(KEY, nonce + (counter & 0xFFFFFFFF).to_bytes(4, 'big'),
                        hashlib.sha256).digest()
        counter += 1
    return bytes(out[:n])


def decrypt_text(raw):
    """Return (ok, plaintext). Unencrypted input passes through unchanged."""
    s = raw.strip()
    if not s.startswith(MAGIC):
        return True, raw
    b64 = s[len(MAGIC):].strip()
    b64 += b'=' * ((4 - len(b64) % 4) % 4)
    try:
        blob = base64.b64decode(b64)
    except Exception:
        return False, None
    if len(blob) < NONCE_LEN + TAG_LEN:
        return False, None
    nonce, ct, tag = blob[:NONCE_LEN], blob[NONCE_LEN:-TAG_LEN], blob[-TAG_LEN:]
    if not hmac.compare_digest(
            tag, hmac.new(MAC_KEY, nonce + ct, hashlib.sha256).digest()[:TAG_LEN]):
        return False, None
    return True, bytes(a ^ b for a, b in zip(ct, keystream(nonce, len(ct))))


def compare(live_base, pack_base):
    same = diff = 0
    details = []
    for dirpath, _, files in os.walk(pack_base):
        for name in files:
            p = os.path.join(dirpath, name)
            rel = os.path.relpath(p, pack_base)
            lp = os.path.join(live_base, rel)
            if not os.path.exists(lp):
                continue
            okp, plain_p = decrypt_text(open(p, 'rb').read())
            okl, plain_l = decrypt_text(open(lp, 'rb').read())
            if not (okp and okl):
                diff += 1
                details.append((rel, 'DECRYPT-FAIL', okp, okl))
            elif plain_p == plain_l:
                same += 1
            else:
                diff += 1
                details.append((rel, 'CONTENT-DIFF', len(plain_l), len(plain_p)))
    print(f'decrypted-and-identical={same}  differing={diff}')
    for d in details[:20]:
        print('  ', d)
    return 0 if diff == 0 else 1


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(compare(sys.argv[1], sys.argv[2]))
