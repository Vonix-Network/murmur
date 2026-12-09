# Gateway resume-path repair reference

## Incident matrix

For each incident, record the exact UTC window and keep these evidence streams separate:

| Stream | Evidence | What it proves |
|---|---|---|
| Service manager | unit result, signal, restart counter, memory/swap peak, PID/start time | process lifecycle and resource termination |
| Kernel | OOM-killer entries and timestamps | kernel resource kill, when present |
| Gateway log | inbound, response-ready/send, shutdown/startup, resume scheduling | user-path chronology |
| Error log | traceback and exact source line | application defect |
| Lifecycle ledger | heartbeat, last memory sample, clean/unclean marker | recovery hypothesis/context only |

A chain such as `kernel OOM kill -> systemd restart -> interrupted session -> resume-path exception` must be reported as multiple causal stages, not as a single generic restart.

## Reproduction and repair shape

The observed resume defect had a post-agent condition that referenced `pending_event` and `pending` before the later dequeue block initialized them. The smallest safe repair removed the premature condition and left initialization/dequeue ordering intact:

1. result normalization;
2. adapter lookup;
3. streaming/TTS finalization;
4. `pending_event = None` and `pending = None`;
5. dequeue/promote queued event;
6. command/drain handling;
7. queued follow-up recursion.

Do not move the condition above step 4. A real queued message must remain authoritative over a synthetic recovery response.

## Focused gates

Run from the exact candidate root and record output paths:

```bash
python3 -m py_compile gateway/run.py
pytest -q tests/gateway/test_restart_resume_pending.py tests/gateway/test_queue_consumption.py
 git diff --check
```

The test command is candidate evidence only. It does not prove the live process loaded the source.

## Activation boundary

Before activation, compare the candidate hash and full dirty-tree inventory with the running service's command line and start time. If the service executes directly from an editable tree containing unrelated changes, classify activation as a whole-tree effect, not a narrow one-file deployment. Keep the old process running until separate restart authority is present; after activation, verify fresh PID, startup milestones, Discord connection, and a real resumed-chat user path.

## Common false conclusions

- A lifecycle ledger's `suspected_oom=False` does not override a systemd `oom-kill` result.
- `active (running)` does not prove that Discord chats respond.
- A complete local Sol command transcript without a durable structured verdict is no verdict.
- A local source hash differing from the running process's loaded tree means the repair is not live.
