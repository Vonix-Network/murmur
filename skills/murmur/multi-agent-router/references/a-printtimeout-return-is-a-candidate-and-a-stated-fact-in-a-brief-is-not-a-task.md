<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## A print-timeout return is a candidate, and a stated fact in a brief is not a task

A CLI worker bounded by a wall clock (`--print-timeout`) can exit **0** with a complete-looking
tree because the clock ran out, not because it finished: the log ends with `terminating N daemon
task(s) on exit` and any self-verification step the brief asked for never ran. Treat that tree as
**candidate-only** — verify its claims yourself before reporting any of them.

- **Hash the delivered artifact against what you test.** Confirm the jar/binary/file under test is
the one the worker built, not an earlier build sitting in the same directory. Same staleness class
as a stale deployed jar.
- **Re-run the proof legs the brief asked for.** A worker cut off before its own `/locate` or
natural-generation check delivered the code and none of the evidence; the parent owns those gates.
- **Separately state what the worker delivered beyond the brief.** A worker that also closed an
adjacent gap (assets, models, lang) has done real work you did not ask for; verify it and credit
it as a finding, because it answers an ownership question you would otherwise have open.

**A gap described in a brief as a *fact* is not the same as a *task*.** "There are no assets, no
worldgen, no structure files" tells the worker why the deliverable is needed; it does not instruct
anyone to create those assets. Do not assume coverage of anything the brief only stated — either
name it as a numbered requirement, or log it as a separate open item with an owner. The failure is
silent in both directions: the worker faithfully ignores it, and the parent later reports it closed
because it was mentioned.
