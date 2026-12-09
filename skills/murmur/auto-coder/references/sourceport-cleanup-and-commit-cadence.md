<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Source-port cleanup and commit cadence

For an owner-authorized language port or fork, keep a source-cleanup ledger beside the port ledger and treat each original source unit as an oracle until its complete replacement is integrated, activated through the real user path, and gated. A bounded helper, model, ABI candidate, or compiling crate does not make the corresponding C/C++ unit removable merely because the upstream repository remains available.

Separate bounded implementation, ledger/documentation, and source-deletion commits so a regression can be reverted without recovering unrelated work. After each completed bounded candidate, run parent-owned gates, commit the verified change, push when the owner has authorized repository updates, and read back the exact remote SHA before reporting it current. Perform deletion only in a later dedicated commit after all callers, build/link rules, platform cells, differential behavior, persisted bytes, and failure paths for that unit pass; use `git rm`, rerun affected gates, and verify the deletion commit on the remote. See `references/source-port-cleanup.md` for the reusable decision table and command recipe.
