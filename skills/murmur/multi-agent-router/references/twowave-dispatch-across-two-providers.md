<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Two-wave dispatch across two providers

Already-dispatched children keep the route they launched with — moving the config between
waves does not migrate a running child, so a correction to a live lane needs `steer`, never
a config change.

```bash
hermes config set delegation.provider <A>; hermes config set delegation.model <id-A>
delegate_task(tasks=[...])        # wave 1, same turn
hermes config set delegation.provider <B>; hermes config set delegation.model <id-B>
delegate_task(tasks=[...])        # wave 2
```
