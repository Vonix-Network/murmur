<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Pitfalls

1. **A coarse venue-class label is a defect.** Mapping voice/stage and text/forum/news
   into a single `kind` makes the plan disagree with its own numeric type; a reviewer will
   reject it. Derive the label from `type`.
2. **Never re-derive a pinned preimage mid-flight.** Discord's overwrite ordering makes an
   unsorted capture unstable, so a byte-stable pin requires the sort; if you already
   published an unstable pin, issue a successor and correct the prose in one pass rather
   than editing the reviewed artifact in place.
3. **A successor dispatch must not overwrite the predecessor's verdict file.** Give every
   round its own versioned output path; if a verdict is lost, mark it superseded and
   restore it as provenance from the captured transcript, not as acceptance evidence.
4. **Do not renumber or reformat the plan to match a reviewer's incidental count.** If a
   reviewer flags a prose count, fix the prose — the reviewed plan and preimage bytes stay
   exactly as they were reviewed.

# Minecraft server-option parity session reference
