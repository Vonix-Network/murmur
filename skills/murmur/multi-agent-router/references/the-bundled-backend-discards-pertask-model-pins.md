<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## The bundled backend discards per-task model pins

`delegation.backend: default` returns the `delegation` config block verbatim from
`route_task()` — its own docstring says it "adds no schema parameters". So
`delegate_task(model=…, provider=…)` is **accepted and discarded**: not a weak pin, no pin.

```bash
sed -n '1,45p' <hermes>/plugins/delegation/default/__init__.py   # what route_task does
```

Two levers exist when a specific model must actually execute:

1. Change the global block (`delegation.model` / `delegation.provider`) — moves every future
   child; back up `config.yaml` first.
2. Bypass delegation and drive the CLI directly, where the pin is real.

**Cheapest proof:** dispatch a one-line task asking the child to report its model, provider,
and a reason. Its own system prompt names them, so one API call settles it. Do this before
labelling any lane with a model name.
