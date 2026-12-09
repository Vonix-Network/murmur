<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 8. Verify each merged feature on the live path

The merge report and the deploy report are different documents. For every PR, name
the observable that proves it is live — a route returning a specific status, a boot
log line that only the new code prints, a database table that only the new schema
creates, an end-to-end action whose side effect you read back.

Delete any probe rows, channels, or keys the verification created, and show the
cleanup (`DELETE n`, surviving key list) rather than asserting it.

# GitHub Repository Management

Create, clone, fork, configure, and manage GitHub repositories, including releases and Actions, plus keeping a repo current and reconciling duplicate copies. Each section here shows `gh` first, then the `git` + `curl` fallback, followed by the owner-authorization rules that gate external effects.
