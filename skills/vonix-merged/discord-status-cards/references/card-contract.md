# Card contract

## Human order

1. What happened?
2. Human outcome: accepted, candidate, blocked, failed, in progress, or authority needed.
3. Why/blocker.
4. Next action.
5. Technical crumbs last.

Never lead with process IDs, digests, or worker jargon.

## Machine-to-human wording

| Machine | Human |
|---|---|
| `candidate_complete` | Worker finished; candidate only |
| same-digest verifier skip | Already reviewed; no new independent check |
| `not_accepted` | Not accepted |
| `candidate_pin` | Candidate commit |
| `exit 0` | Process exited cleanly; not acceptance |

Keep exact identifiers only in a low Technical field or copyable line.

## Discord limits

- title ≤ 256
- description ≤ 4096
- ≤ 25 fields
- field name ≤ 256; value ≤ 1024
- footer ≤ 2048
- total embed text ≤ 6000

## Multiline entries

Keep heading/prose outside. Put each logical multiline entry in one fenced `text` block. This applies to paths, skills, files, artifacts, IDs, commands, and any related lines that benefit from alignment or copying. Use separate fences for separate logical entries.
