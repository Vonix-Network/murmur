# Provider-versus-local conversation-drop attribution

Use when a conversation appears to stall, drop, or become unresponsive during a long curation/operations session. This is an evidence recipe, not a claim that any provider or gateway is at fault.

## Evidence order

1. Capture the local gateway/service process state and the session's timestamp window without restarting anything.
2. Read local gateway logs for the exact request attempt, provider, route/base URL, model, HTTP status, retry count, and terminal classification. Redact all credentials and private payloads.
3. Correlate the last successful local tool/assistant event and the first subsequent event. Check for local process exit, restart, OOM, gateway state corruption, Discord transport error, tool timeout, or policy block.
4. Classify only from evidence:
   - provider-side: an explicit upstream HTTP error (for example 401/403/429/5xx), provider timeout, route rejection, or provider disconnect, with the local gateway remaining alive;
   - local-side: gateway/process exit, restart, state/transcript error, local transport failure, or tool/runtime failure before an upstream request;
   - ambiguous: missing timestamps, no request record, conflicting signals, or a proxy/Routera error that does not identify the failing layer.
5. Verify recovery separately. A later successful tool call proves local continuity, not that the original provider request succeeded. A provider error proves the provider response, not that Discord delivery was healthy.

## Reporting

Report the exact time window, evidence source, classification, confidence boundary, and unrelated local failures separately. Do not blame Routera from configuration alone, and do not call a local gateway crash from a single user-visible gap. Do not restart, rotate credentials, or change routing as part of attribution unless separately authorized.
