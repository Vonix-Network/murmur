<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Verification matrix

Before deployment, run focused helper/contract tests, the full relevant suite, syntax/build/lint/diff checks, and an exact independent review of the pinned candidate. After activation:

- verify a fresh PID/start time, clean startup journal, and no auto-sync failure lines;
- read back per-ticket startup reconciliation evidence;
- compare live Discord message IDs against stored `discord_ticket_messages` IDs for every active ticket, excluding only the configured bot's opening snapshot; report missing and unexpected sets, not just counts;
- verify duplicate Discord IDs are zero;
- verify the served dashboard asset hash matches the local accepted artifact and that the unauthenticated API status remains the expected auth response;
- if a fresh event is required, use a disposable test channel or an explicitly authorized live test post. Do not create a synthetic message in a customer ticket merely to manufacture evidence.

Historical reconciliation and ID parity are strong live evidence, but they do not prove a post-deploy third-party event unless one actually occurs. State that gate honestly and offer a bounded owner action when needed.
