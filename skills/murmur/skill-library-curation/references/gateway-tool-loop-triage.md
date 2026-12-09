# Gateway tool-loop triage

Use this reference when a Discord or other gateway chat shows repeated friendly tool-progress labels, especially memory add/remove pairs.

## Classify before repairing

A healthy service is not the same as a healthy turn. Separate these signals:

- **Service/platform health:** systemd state, PID/restart count, platform connection state.
- **Turn health:** session message/tool counts, repeated tool names, timestamps and call intervals, malformed-argument warnings, and whether the turn eventually reaches a final response.
- **Authoritative state:** the backing file/database or external read-back. UI progress labels and screenshots are presentation, not proof of mutation.

A fixed-interval oscillation of the same tool operations is a runaway turn even when the gateway remains active and the platform stays connected. A final output-limit truncation is an additional turn-failure signal.

## Read-only evidence pattern

1. Identify the exact session and time window.
2. Query transcript rows by `role`, `tool_name`, and timestamp; count calls and summarize intervals without printing protected payloads.
3. Inspect logs for malformed tool-call arguments, output-limit truncation, API failures, and platform send/edit failures.
4. Read back the authoritative artifact structurally or by safe content counts. Do not infer durable state from progress-bubble count.
5. Preserve context and choose the smallest scoped action. Do not delete a session or restart the gateway solely because the chat is noisy.

## Curation rule

Save the discriminator and evidence pattern, not the incident's one-off IDs, user text, or a claim that a repair succeeded unless the repair was actually exercised and independently read back.
