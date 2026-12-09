# Repair-loop evidence pattern

Use this as a compact implementation/reference aid; it is not acceptance authority.

## State transitions

```text
rejected/blocked candidate
  -> inspect current tree
  -> successor pin
  -> worker candidate
  -> parent gates
  -> independent verifier
  -> accept recommendation OR repair again OR block/escalate
```

## Canonical pin digest

Omit only the top-level `pin_digest`, recursively sort JSON object keys, preserve list order, use compact UTF-8 JSON, then SHA-256:

```python
import hashlib, json
pin = json.load(open(pin_path, encoding="utf-8"))
pin.pop("pin_digest", None)
canonical = json.dumps(pin, sort_keys=True, separators=(",", ":")).encode()
digest = "sha256:" + hashlib.sha256(canonical).hexdigest()
```

Never compare this digest with `sha256sum` of the pretty-printed file.

## Candidate repair packet

Require: pin/digest, changed paths, candidate-only status, exact gates and outputs, unresolved findings, side effects, and next action. Never allow `accepted` from a worker.

## Parent reconciliation

Before recording acceptance, verify the report exists, the candidate/pin match, fresh gates ran, P0–P2 blockers are empty, and live/deployment/effect authority is separately recorded. A PASS report cannot override contradictory parent inspection.

## Provider fallback record

Record unavailable lanes as availability blockers, not review results. Preserve the same-risk verifier class and independence. If no approved independent route completes, keep the candidate blocked. Sanitize external review packets and verify their digest without printing secrets.

## Security-control checklist

For auth/control-plane repairs, explicitly inspect:

- live linked-user authorization and banned/demoted/disabled behavior;
- scope guards on every read/mutation route;
- replay, expiry, rotation, atomic consume/session/audit behavior;
- CSRF/origin/cookie/session binding;
- UID/username provenance and root/socket policy;
- SQL role revokes, owner-level bypasses, append-only audit behavior;
- legacy bearer paths and separate MCP credential domains;
- executable negative tests, not only source-string assertions;
- missing live migration/deployment evidence.
