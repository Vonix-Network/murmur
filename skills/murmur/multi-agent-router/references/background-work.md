<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Background work

For a bounded worker launched with completion notification, dispatch once and continue useful parent work. The notification is the wait mechanism. A single status check on request is fine; repeated polling is not. If no useful parent work remains, end the turn rather than spending repeated face turns watching a worker.
