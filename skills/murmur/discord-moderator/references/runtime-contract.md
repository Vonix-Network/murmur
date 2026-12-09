<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Runtime contract

Store a JSON setting under `discord_settings.key = 'application_submissions'` with explicit fields:

```json
{
  "enabled": true,
  "channel_id": "<staff-channel-snowflake>",
  "dashboard_url": "https://admin.vonix.network/discord/applications",
  "include_answers": false
}
```

Completed submissions publish a metadata-only embed. Safe fields are application name/slug, applicant mention/username, submission ID, answer count, submitted timestamp, and a dashboard link. Never copy answer text/value, passwords, tokens, recovery codes, API keys, connection strings, or other secrets into Discord messages, logs, audit payloads, or candidate artifacts.

Do not attach Discord components/buttons or add a Discord approval/denial route. The embed must explicitly direct staff to the Admin Dashboard. The dashboard transition persists the authenticated account in `decided_by` and the application audit actor; display the decision account in submission detail.

Persist notification outcome fields on the submission:

- `notification_channel_id`
- `notification_message_id`
- `notification_sent_at`
- `notification_error`

Audit `submission.embed_posted` and `submission.embed_failed` with channel/message metadata only. A notification failure must not erase or reverse the submitted application.
