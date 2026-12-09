<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Decision table

| Evidence state | Disposition |
|---|---|
| Rust helper/model/ABI exists; original callers or runtime path remain | Keep original as oracle |
| Rust crate passes local tests but no differential or real user-path gate exists | Keep original; report candidate only |
| Replacement is complete but a platform/build gate is unavailable | Keep original; record blocker and do not claim deletion eligibility |
| Complete replacement, callers migrated, failure/persistence gates pass, real path exercised | Dedicated deletion review/commit may proceed |
| Deletion commit changes unrelated files or generated output | Abort, restore the scope, and split the commit |
