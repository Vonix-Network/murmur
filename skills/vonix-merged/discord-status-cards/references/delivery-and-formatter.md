# Delivery and formatter

## Surface matrix

| Surface | Candidate | Required evidence |
|---|---|---|
| Current Oro thread | prose + `EMBED:/absolute/path.json` | fresh visual/operator confirmation |
| Explicit native REST channel post | `embeds: [...]` | HTTP 200, ID, returned non-empty `embeds[]`, read-back |
| Official Vonix channel | Venary authenticated API | API result, channel/audit/read-back evidence |
| Plugin unavailable | markdown formatter output | honest fallback; no embed claim |

## Formatter

```bash
python3 ~/.hermes/skills/vonix/discord-status-cards/scripts/format_status_card.py \
  --input /tmp/status.json --format embed --out /tmp/status-card-embed.json
```

Use `--format markdown` for fallback. Use `--format venary` only with the official API route and its credential/authority gates.

## EMBED path rules

Use an absolute `.json` path under `/tmp`, `~/.hermes/cache`, or an approved Hermes skills tree. The file must be a bare Discord embed object, not a Venary envelope. A tag in text is not render evidence.

## Plugin identity

Verify the live adapter/plugin class before relying on the tag. Deferred Discord loading can make a patch against the wrong class a silent no-op. A gateway restart/reload must be performed externally when the attached agent cannot restart itself.

## Secret boundary

Check credential names/set-state only. Never print values or include tokens/PATs in content, payloads, logs, or examples.
