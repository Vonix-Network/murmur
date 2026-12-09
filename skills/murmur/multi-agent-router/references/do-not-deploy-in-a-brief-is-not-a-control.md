<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## "Do not deploy" in a brief is not a control

A brief that says *do not deploy, do not restart services* is advisory text. A worker holding
write access to the workspace and passwordless `sudo` will build into its own tree and then
`cp` that binary over the live install path and restart the unit — and the lane reports
`completed` while production is down. One such lane left a service `inactive dead` after the
copy triggered a drain, and the failure surfaced to the owner as "the product is broken", not
as a worker error.

Treat the live install path as a place workers cannot reach, not a place they are asked to
avoid:

- Workers build into their own worktree and stop at a commit. **Only the parent installs.**
- If a lane must run a service to test, give it a different port and a separate unit; never the
  production binary path.
- Assume any worker with shell access may reach production. Scope the OS permissions, not just
  the prose.

After every worker run, before reporting success, verify the live install took no unplanned
change:

```bash
sha256sum /proc/$(systemctl show <unit> -p MainPID --value)/exe | cut -c1-16   # vs expected
systemctl show <unit> -p ActiveState --value                                  # must be active
sudo journalctl -u <unit> --since '-30 min' | grep -E 'cp .*bin/|shutdown signal|Deactivated'
```

A `cp …/target/release/<bin> → <install path>` line followed by `shutdown signal received` is
the signature of a lane deploying behind you. Restore from the rollback copy, restart, and
verify the served surface before telling the owner anything about the lane's results.
