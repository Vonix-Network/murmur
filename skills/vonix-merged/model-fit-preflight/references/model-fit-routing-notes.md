# Model-fit routing notes — observed Hermes/Routera case

## Observed route failure

Hermes attempted Routera Codex with model `xai/grok-4.5` and received:

```text
ResponseError(code='model_not_found', message='Model "grok-4.5" is not supported by any configured account in this group', type='upstream_error')
```

The request reached `https://api.routera.one/v1`; Hermes retried the failed route and then used a same-risk fallback. This indicates upstream account-group entitlement/model inventory failure. It does not by itself indicate malformed local configuration.

## Observed Hermes routing facts

- Hermes v0.18.2 was installed.
- Profile default was observed separately from the owner-facing session override.
- The active session was switched to Routera Luna for correctness-sensitive orchestration work.
- `delegation.model` and `delegation.provider` were unset in the inspected config, so native children would inherit the parent route unless explicitly overridden.
- Auxiliary compression was configured separately from the main model; auxiliary success is not evidence that the same route is suitable as the main brain.
- Hermes documentation states that main-model configuration changes apply to new sessions, while `/model` changes an active session. Mid-session switching can reset prompt-cache benefits.

## Economic routing lesson

Do not collapse these into one “Grok” price/capability bucket:

1. paid Routera Grok endpoint;
2. subscription-backed SuperGrok worker;
3. OAuth/free-capacity `grok` CLI worker.

They may expose similar model names while consuming credits differently and having different entitlements. Use a CLI worker for broad non-sensitive candidate generation only after checking OAuth/plan capacity; follow with deterministic gates and an independent reviewer when required.

## Interactive document lesson

For a human-readable orchestration flowchart, keep the selected-node inspector visible in a sticky right column while the flow/document scrolls independently on desktop. Collapse to one column on mobile. Verify every selectable node has a matching inspector map, `aria-pressed` state, deep-linkable hash, and browser-tested selection.
