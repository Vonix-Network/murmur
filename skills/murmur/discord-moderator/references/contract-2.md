<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Contract

- The Discord bot owns one webhook per numbered ticket channel. Admin replies must use `WebhookClient`, never silently fall back to the default bot identity.
- Webhook username is the authenticated admin's sanitized display name; resolve the site avatar first, then a trusted Discord avatar URL if available, then `https://vonix.network/assets/vonix-logo.png`.
- Store only an encrypted webhook token at rest. AES-256-GCM with a random 96-bit IV and authentication tag is appropriate; derive the key from an existing protected service secret and never project/decode it into API, Socket.IO, or logs.
- Gateway messages from the owned webhook are not ordinary inbound rows, but they must be usable to reconcile an ambiguous admin delivery.
