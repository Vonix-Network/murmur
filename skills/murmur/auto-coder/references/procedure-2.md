<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Procedure

1. **Pin the real roots.** Read the canonical repository, branch, `HEAD`, remote, worktrees, and dirty state. Inventory the original source unit, its headers, build/link entries, callers, generated outputs, and the exact Rust replacement. Do not use a README or worker summary as the inventory.
2. **Classify the replacement.** Mark the source unit `KEEP — ORACLE/UNPORTED` when the replacement is a helper, model, ABI seam, isolated crate, or candidate not activated through the production path. Mark it `DELETE-CANDIDATE` only when the complete behavior and every production caller are mapped.
3. **Run the deletion gates.** Before removal, prove all of the following for the exact unit:
   - every symbol, layout, failure path, and persisted-byte behavior has a source-grounded replacement;
   - callers, CMake targets, link rules, runtime loaders, and supported platform cells no longer depend on the original;
   - differential or behavioral tests cover both success and failure paths, and the real application/user path exercises the replacement;
   - platform/build and regression gates pass, or the exact environment-unavailable gate is recorded as unavailable rather than passed;
   - licenses, attribution, headers, submodule boundaries, and upstream references remain preserved.
4. **Integrate before deleting.** For an isolated worker, compare changed paths against the live successor and transfer only minimal applicable hunks. Run formatter, tests, lint, docs, focused oracle/parity checks, and the relevant workspace/build gates on the merged bytes. Re-read `HEAD` and status immediately before committing.
5. **Commit in two phases.** First commit the verified replacement and update the port/cleanup ledgers. Push and verify `git ls-remote <remote> <branch>` equals local `HEAD`. Only after that candidate is stable, make a separate cleanup commit containing `git rm` for the now-eligible original source, rerun affected gates, push, and read back the deletion commit.
6. **Preserve recovery.** Git history and the upstream remote remain references, but neither substitutes for a correct local candidate or a restorable deletion commit. Keep the cleanup ledger row with the removed paths, replacement commit, gates, remote SHA, and any unavailable platform evidence.
