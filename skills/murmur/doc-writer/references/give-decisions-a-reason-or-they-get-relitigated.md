<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Give decisions a reason, or they get re-litigated

A rule with no mechanism is a preference, and a new owner with a working build will change
it. Every load-bearing rule carries the failure it prevents:

- **A merge is a material successor and inherits no gate result.** Re-run the gates on the
  merged tree.
- **Do not change a test to make it pass.** If a gate is red, the code or the gate is wrong,
  and only one of those is a fix.
- **Mutation-prove a gate that guards something real** — revert the fix, watch it go red.
  An unproven gate is decoration.
- **State what you were not able to do.** An honest "not verified" outranks a confident claim.

These belong in the document, not only in a chat message that scrolls away.
