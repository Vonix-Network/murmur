<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## A model/provider pin is a claim until the batch header proves it

Passing `model=` and `provider=` to a dispatch does not guarantee the child ran on that
route: `delegation.model` / `delegation.provider` in the profile's `config.yaml` are the
inherited default, and a dispatch can silently resolve to them instead. The completion
header states what actually ran (`Role: leaf   Model: <id>`), so read it and compare against
the pin before reporting a worker as "the Haiku pass" — attributing work to a model that
never executed it is a false evidence claim, even when the output is fine.

Check the configured default first, and prefer pinning it per wave over trusting the
argument:

```bash
grep -A6 '^delegation:' ~/.hermes/profiles/<profile>/config.yaml   # inherited default
```

If the header disagrees with the pin, say which model actually ran and why (inherited
default), then re-dispatch pinned at the launcher level rather than re-asserting the pin.
Two lanes that both silently ran the default model are not a cross-model comparison no
matter what the brief asked for.

### The default delegation backend has no per-task model support at all

On the bundled `delegation.backend: default`, `route_task()` ignores the task mapping entirely
and returns the `delegation` config block verbatim — its own docstring says it *"adds no schema
parameters"*. So `delegate_task(model=…, provider=…)` is **accepted and discarded**: not a weak
pin, no pin. Every child runs `delegation.model` on `delegation.provider`, and no brief wording
changes that.

```bash
sed -n '1,45p' <hermes>/plugins/delegation/default/__init__.py   # what route_task actually does
ls <hermes>/plugins/delegation/                                  # other backends, if any
```

Only two levers exist when a specific model must actually execute:

1. **Change the global block** (`delegation.model` / `delegation.provider`) — moves every future
   child. Back up `config.yaml` first; it is a one-line revertible edit affecting all lanes.
2. **Bypass delegation and drive the CLI directly** (`claude -p …`, `hermes -m …`), which pins at
   the launcher where the pin is real.

**Cheapest possible proof:** dispatch a one-line task asking the child to report the model and
provider it believes it is running as, plus a reason. Its own system prompt names them, so the
answer settles it in one API call — far cheaper than discovering the lie across two multi-hour
lanes. Do this before labelling any lane with a model name, and require a `model_assertion`
field in expensive workers' output schemas so drift is self-reported.

Attribution errors are not cosmetic: reporting work as "the Haiku pass" when GLM did it makes
every downstream comparison, cost report and routing decision wrong, and an owner watching the
provider dashboard sees the mismatch immediately.
