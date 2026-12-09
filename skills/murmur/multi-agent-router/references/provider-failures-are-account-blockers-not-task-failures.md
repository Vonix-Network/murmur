<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Provider failures are account blockers, not task failures

A worker that dies after hours is usually not the task's fault. Read the real error body before
classifying, and distinguish three cases that need different responses:

- **`HTTP 402` / no active plan / "wallet balance can't cover this model"** — account or
  entitlement exhaustion. Retrying is pointless. Find another route that serves the model.
- **Repeated "provider unresponsive / N consecutive stale attempts"** — the route is dead for
  that session. Start a fresh session rather than resuming the dead one.
- **A single transient `429` with `retry-after`** — wait out the window; not a blocker.

```bash
# resolve a wrapper's friendly summary back to the real status
env -u HERMES_GATEWAY_URL -u HERMES_GATEWAY_PORT <hermes> -p <profile> --provider <prov> \
  -m <model> --ignore-rules -t terminal -z "say ok" 2>&1 | grep -iE 'credit|402|billing|balance'
```

**Do not trust a configured `default_model` as proof the provider serves it.** When a route is out
of credit the fix is usually a *different provider entry*, and the same model family is often
served under a different id there (bare name on one route, vendor-prefixed id on another).
Enumerate candidates across every `chat_completions` provider at once, then probe the one you
intend to use with a real one-line reply before dispatching hours of work to it.
