<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 7. Deploy what actually changed, and only that

- Restart only the units whose binary changed. Prove the untouched one by hashing it
  against its pinned value and reporting `unchanged, not restarted`.
- An installer that deliberately stages without starting (to avoid a token/session
  conflict) needs an explicit, separate start. Do not read its "STAGED" line as done.
- When two services would contend for one external session (a Discord gateway, a
  singleton lock), a **restart** of the incumbent is the correct cutover; a second
  instance is not. Confirm the contender is disabled first rather than assuming it.
