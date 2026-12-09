<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## 6. Reconciliation, acceptance, rollback

The acceptance record states that the rename happened; the effect record states that the
owner authorized it and it was executed. Keep them separate, and do not read a clean
pre-flight as acceptance.

- Record the pinned plan hash, the plan id count, the independent verifier's verdict, and
  an explicit `effects: NOT_PERFORMED` until the apply actually runs.
- Rollback is the pinned preimage: it holds every original name, so a full revert is one
  pass of the same PATCH loop in the opposite direction.
