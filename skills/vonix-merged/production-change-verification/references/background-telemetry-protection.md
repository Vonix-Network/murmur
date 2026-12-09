# Background telemetry and automated protection

Use this reference when a production feature polls an external control plane, calculates a threshold from usage versus configured capacity, and may perform a bounded remediation action.

## 1. Model the sample explicitly

External APIs commonly split the fields needed for one decision:

- a live usage endpoint: current state, memory/CPU/disk usage, uptime;
- a server-information endpoint: configured limits, feature limits, or quota metadata.

Construct one internal sample with explicit fields such as:

```text
fetched_at
state
usage_bytes
limit_bytes
remaining_bytes
```

Validate every field before publishing it. Missing, blank, malformed, stale, non-finite, negative, or unsafe-integer values are unavailable—not zero. Preserve the distinction between:

```text
unavailable telemetry
valid telemetry with recovered status
valid telemetry with threshold breach
```

Do not expose raw credentials, signed URLs, tenant payloads, or unbounded upstream errors in status or evidence.

## 2. Get the freshness clock right

If a poll records `now` before awaiting network calls and then compares the returned sample timestamp to that earlier value, a valid in-flight sample can appear to be from the future and be rejected. Capture the comparison time after the complete sample has been fetched, or use one monotonic/request-completion timestamp consistently.

Keep duplicate detection separate from freshness validation. A duplicate sample should not reset a breach counter; an invalid or stale sample should clear/hold the remediation decision according to the pinned fail-closed policy.

## 3. Reuse the combined path everywhere

Normal polling and post-remediation verification must use the same source contract. If the usage endpoint omits configured capacity, a boot check that reads only usage cannot prove valid memory telemetry. `verify_boot` should:

1. fetch current usage/state;
2. fetch configured capacity/limit;
3. validate the combined sample and remaining value;
4. require the target state (`running`) and valid telemetry before success.

This prevents a restart from being marked successful when the server is running but its capacity data is missing or malformed.

## 4. Separate feature gates from functional proof

Record these as separate gates:

```text
flag enabled
→ worker initialized
→ eligible policies/targets found
→ downstream credentials usable
→ fresh samples received
→ threshold/debounce state correct
→ action countdown recorded
→ bounded action executed
→ terminal history committed
→ post-action state and telemetry verified
```

`enabled`, `started`, `connected`, service-active, HTTP 200, and a startup log are only narrow observations. They do not prove functional polling or remediation.

## 5. Bounded remediation sequence

For a player/data-impacting restart, use a closed sequence selected from validated policy fields:

```text
announce
save-all flush
save-off
kick players
stop
(optional kill only when explicitly enabled)
wait for authoritative offline
start
wait for running + valid combined telemetry
record succeeded/failed terminal state
```

Do not construct arbitrary commands from policy input. Default kill to disabled. If `wait_offline` times out or returns an unknown state, fail closed and do not issue `start`; record the exact failing stage and a bounded sanitized message. Do not infer success from an accepted power request.

The wait must be finite and appropriate for the measured runtime. A five-minute bound was required for one slow modded server after a 120-second bound failed; the general rule is to choose a bounded value from observed shutdown behavior, preserve the action deadline, and test transient `stopping` → `offline` transitions.

## 6. Live-cycle verification

Before a real action, read back:

- exact panel lane and server identity;
- policy enabled state, threshold, confirmation count, countdown, cooldown, and kill setting;
- current state/player impact when available;
- action-lock and history pre-state;
- rollback/abort path and owner effect authority.

After activation, verify independently:

- fresh supervised service PID/start time and stable restart count;
- monitor status route with `enabled`, `started`, `connected`, error state, sample timestamp, usage, limit, remaining value, and phase;
- durable history row for every action, including the exact failing stage if unsuccessful;
- action locks cleared and cooldown state read back;
- post-action server state plus fresh combined telemetry.

A naturally occurring eligible breach may be observed when the owner has separately authorized the protection effect. Do not create an artificial breach, lower thresholds, clear cooldowns, or issue a manual restart merely to manufacture acceptance evidence. If the live cycle is still counting down, observe it through durable history and avoid starting a duplicate watcher.

## 7. Interrupted observation recovery

A timeout from a shell wait or watcher is not itself proof that the underlying process failed. First inspect whether the watcher still exists, then read the authoritative history, service state, monitor status, and action lock. If the watcher is gone, do not rerun its full action command; run a fresh read-only read-back. If an action is still in progress, do not start a second watcher that could duplicate effects; attach only a read-only observer.

When a material fix is found after review or during live validation, invalidate the prior candidate/verdict, issue a successor pin, rerun parent gates, and obtain one fresh independent review. Do not patch a reviewed pin in place.

## 8. Evidence interpretation

Use truthful terminal outcomes:

- `PASS`: exact sample fields valid and required bounded action plus post-action verification succeeded;
- `FAIL`: a required gate failed, with exact stage and sanitized reason;
- `BLOCKED`: required route, credential-presence state, authority, rollback, or verifier evidence unavailable;
- `UNAVAILABLE`: only the specific evidence path that was intentionally not exercised.

Never promote a source fix, unit test, service-active state, API 200, dashboard rendering, or worker self-report into full production protection acceptance without the exact live effect evidence or an explicit, visible residual stating that the live effect was not exercised.