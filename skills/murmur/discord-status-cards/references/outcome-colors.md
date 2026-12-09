# Status card outcome colors

| Outcome | Color | Hex | Use |
|---|---|---|---|
| Accepted / healthy | green | `#2ECC71` | Real acceptance or verified healthy path |
| Candidate / needs review | yellow | `#F1C40F` | Worker done, not accepted, parent still open |
| Rejected / hard fail | red | `#E74C3C` | Gate fail, crash, Sol substantive reject |
| Info / in progress | blue | `#3498DB` | Non-terminal updates |
| Authority needed | orange | `#E67E22` | Owner must pin an effect |
| Neutral brand | purple | `#7C3AED` | Generic Vonix status with no verdict |

## Exit code trap

`exit 0` only means the process finished. It does **not** choose green.

- exit != 0 → red
- exit 0 + not accepted + same-digest Sol reject → yellow
- exit 0 + accepted → green
- needs owner effect authority → orange regardless of exit 0
