# Frozen Candidate Report Finalization

Use this recipe when a candidate packet must carry a stable self-digest without embedding a circular full-file hash.

1. Complete parent checks, source/test byte-identity checks, and the pre-finalization root inventory first.
2. Build the report object once. Include the complete acceptance manifest and root-closure/generated-artifact policy. Do not include a `full_sha256` field, placeholder, stale expected hash, timestamp, or mutable verifier result inside the report if the full report SHA is meant to be external.
3. Compute the canonical self-digest from the parsed report object with only `report_digest` removed:
   ```python
   canonical = json.dumps(
       report_without_report_digest,
       sort_keys=True,
       separators=(",", ":"),
       ensure_ascii=False,
   ).encode("utf-8")
   value = hashlib.sha256(canonical).hexdigest()
   ```
   Object keys are sorted; list order is preserved. Store only `value`, the algorithm, and this exact recipe in `report_digest`.
4. Serialize the finalized report for disk (pretty JSON is fine), parse it back, and independently recompute the canonical digest from the file. Require exact equality with the declared value and valid JSON.
5. Compute the report's ordinary full-file SHA only after finalization, as an external pin returned to the parent or stored outside the candidate root. Never put that full-file SHA back into the report; doing so changes the bytes and invalidates the external pin.
6. Re-enumerate the candidate root after report creation. Require exactly the declared artifacts, no directories, and no verifier-generated `__pycache__`/`.pyc`. After this inventory and hash capture, stop all writers and do not rewrite the candidate root.

The report should explicitly say: “The full report SHA is an external pin computed after report finalization; it is intentionally not embedded in this report.” A report that changes after inventory, declares a stale full hash, or has a self-digest mismatch is stale packet-integrity evidence even when source and tests pass.
