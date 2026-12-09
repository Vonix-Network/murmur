# Terra packet digest reconciliation

Use this when an exact-candidate Terra review reports a pin or manifest digest mismatch even though parent preflight says the candidate is unchanged.

## Two hashes, never one

For a self-referential JSON pin, record both values:

- **Raw file SHA-256:** SHA-256 of the complete file bytes, including the recorded digest field.
- **Canonical digest:** SHA-256 of compact, sorted-key UTF-8 JSON after omitting only the top-level self-digest field; this must equal the recorded digest value.

Do not compare the raw file hash to the canonical digest. Put both values, their names, and the encoding rule in the verifier brief and required verdict schema. Compute them mechanically from the authoritative file; never transcribe by hand.

A bounded Python check:

```python
import hashlib, json
from pathlib import Path

p = Path("PIN.json")
raw = p.read_bytes()
data = json.loads(raw)
recorded = data.pop("pin_digest")
canonical = json.dumps(
    data, sort_keys=True, separators=(",", ":"), ensure_ascii=False
).encode("utf-8")
assert hashlib.sha256(canonical).hexdigest() == recorded
print("RAW=" + hashlib.sha256(raw).hexdigest())
print("CANONICAL=" + recorded)
```

## Packet-defect recovery

If Terra treats a canonical digest supplied by the packet as a raw file hash, or otherwise reports a mismatch caused by ambiguous packet encoding:

1. Preserve the original brief, transcript, output path, route header, and exit state unchanged.
2. Stop or invalidate the affected review; do not use its opinion as candidate evidence.
3. Reconfirm the candidate root, base commit/tree, manifest path/hash, all changed-file hashes, artifact hash/size, and zero verifier mutations.
4. Create a versioned successor brief/output directory. Do not repair the old brief or reuse its verdict path.
5. State both digest encodings explicitly and require both in the verdict object.
6. Run a fresh fixed-marker probe with the exact Terra model, actual provider, read-only sandbox, and reasoning setting.
7. Retry the same frozen candidate once. A candidate successor is not required when only the packet changed.
8. After exit, require exact candidate identity, route-header match, durable JSON, and unchanged source/artifact hashes.

Classify the original event as `VERIFIER_PACKET_DEFECT` or `BLOCKED_NO_VERDICT`, never as a candidate rejection. Only a later exact-identity Terra verdict can accept or reject the candidate.

## Capacity-reopen boundary

A user report that the route should work again permits a fresh, unique, bounded attempt; it does not prove substantive capacity. Preserve prior attempts, avoid overlapping runs, and keep route-probe success separate from substantive review completion. If the corrected retry times out or lacks a complete verdict, fail closed as `BLOCKED` unless the owner explicitly changes the verifier contract.