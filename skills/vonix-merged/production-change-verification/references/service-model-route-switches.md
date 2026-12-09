# Service-backed model/provider route switches

Use this reference for a live service model change where the provider endpoint, wire protocol, and service-account ownership all matter.

## Route tuple

Bind and record, without exposing credentials:

```text
provider identity + exact catalog/runtime model ID + wire protocol
+ endpoint host/path + credential-presence state + service user/group
```

A friendly model label is not route evidence. For an OpenAI-compatible AWS Bedrock Mantle endpoint, the runtime shape is a named/custom endpoint with `provider: custom`, `base_url`, and explicit `api_mode: chat_completions`. Native `bedrock` is a different runtime path (AWS SDK/Converse/IAM semantics) and must not be substituted unless explicitly requested.

## Secret-safe mutation recipe

1. Inspect the live target config and approved source config structurally. Locate the endpoint by exact endpoint identity, not a guessed provider name. Report only endpoint host/path, model IDs, protocol, and credential presence.
2. Create a mode-0600 backup before mutation.
3. Change only the intended model/provider route fields. Preserve credential fields and unrelated service/trust-gate settings.
4. Write atomically, parse the resulting YAML, and assert the exact route tuple.
5. Restore/verify the service account ownership and mode 0600 on the target config. Atomic replacement commonly inherits the operator's ownership, leaving the daemon unable to read the file.
6. Run the service's pre-restart verification. Do not restart on a parse, ownership, or route assertion failure.
7. Restart with the owner-authorized operator command.
8. Verify fresh post-restart evidence: service active/running, readiness or dependent health, new runtime PID/start timestamp, config read-back, and the service-specific verification suite.

## Acceptance boundary

- A backup path proves only that a backup was created; it does not prove rollback was tested.
- A parsed config proves only syntax and persisted selection; it does not prove the provider route is reachable.
- A running service proves process state only; it does not prove the new model is handling requests.
- Keep credential values out of command output, diffs, reports, and evidence packets. Presence/absence and structural metadata are sufficient.
