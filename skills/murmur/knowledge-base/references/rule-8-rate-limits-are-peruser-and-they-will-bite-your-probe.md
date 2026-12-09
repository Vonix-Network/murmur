<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 8: rate limits are per-user, and they will bite your probe

The internal tool layer may rate-limit per `discord_user_id` (falling back to the caller
IP). Probes that omit it all share the loopback bucket and 429 out mid-verification.
Read the limiter source for the real window/quota before assuming an outage, and pass a
distinct id for operator verification.
