<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Worker packet

```json
{
  "status": "candidate_complete|blocked|needs_escalation|failed",
  "ticket_id": "...",
  "pin_digest": "sha256:...",
  "candidate_digest": "sha256:...",
  "role": "implementer|researcher",
  "mechanism": "hermes_child|claude_code|codex|grok_build|opencode",
  "changed_files": [],
  "requirements": [
    {"id": "R1", "disposition": "satisfied|unsatisfied|unknown", "evidence_ids": []}
  ],
  "evidence": [
    {"id": "E1", "command": "...", "target": "...", "exit_code": 0, "outcome": "...", "artifact": "..."}
  ],
  "assumptions": [],
  "unresolved": [],
  "side_effects": [],
  "confidence": {"overall": 0.0, "lowest_area": "..."},
  "recommended_next_action": "independent_verification|parent_repair|operator_action_required"
}
```

Confidence is routing metadata only. It is never evidence.
