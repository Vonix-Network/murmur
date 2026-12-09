<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Steering is queued, not delivered

`delegate_task(action='steer')` returns `status: queued`, which is admission, not arrival. A
steer that never reaches a delivery boundary is dropped. After steering, grep the live
transcript for a distinctive phrase from the message before assuming the worker has it:

```bash
grep -c '<distinctive phrase from the steer>' <live_transcript>
```

Zero hits means delivery is unconfirmed. A correction file in the parent's workspace is not a delivered steer. For CLI workers, verify the actual launcher/gateway supports a live steering channel; otherwise carry the correction into a supported same-session continuation after quiescence, or safely checkpoint and re-dispatch when the correction invalidates ongoing work. Never create a second writer in the same lane while its predecessor is active. Verify the continuation's first real session event before reporting recovery launched successfully; local help alone may advertise options the gateway adapter rejects.
