---
name: event-driven-bot-signals
description: Design event-driven bot notifications; use for meaningful alerts, channel routing, suppression, embeds, and operator-safe delivery.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/event-driven-bot-signals sha256:1471c4deb3419f2d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Event-driven bot-signals router

Use for monitoring/trading daemons or bots that emit Discord/Slack/Telegram alerts, especially when the requirement is meaningful signals only, anti-spam suppression, explicit channel routing, or high-quality embeds.

## Hard contract

- Destination is explicit configuration/owner input; never infer the home channel, DM, or current conversation. Treat channel IDs and tokens as sensitive metadata and never print them.
- Separate condition detection, debounce/suppression, event identity, persistence, rendering, delivery, and read-back. Persistent conditions must not produce repeated notifications without a documented change/window.
- Fail closed on missing/ambiguous destination, stale state, malformed payload, unauthorized effect, provider failure, or uncertain delivery. A local log is not a delivered message.
- Render for human scanning: title/summary first, meaningful fields only, timestamps/units/status, stable colors, and bounded content. Avoid dumping raw telemetry.
- Verify effective runtime configuration, service restart/activation, one positive delivery, duplicate suppression, and failure behavior. Publication/messaging remains separately owner-authorized.
- For long-running jobs, operator visibility is part of correctness: use a detached cadence of 60 seconds or less by default, include concrete progress/rate/units when available, and state the next gate and effects not performed. If the status sidecar lacks a counter, augment it with one bounded read-only probe of the existing worker; never launch a competing scan merely to report progress.

## Long-running job status

For the reusable worker-counter, cadence, duplicate-prevention, and exact message read-back pattern, load `references/long-running-progress-readback.md`.

| Need | Reference |
|---|---|
| notifier implementation packet | `references/notifier-module-template.md` |
| embed/message style | `vonix/discord-rich-messaging` or `vonix/discord-status-cards` |
| suppression/debounce design | `references/notifier-module-template.md` |

Use the project’s actual service/config paths and live tool registry. Never use the historical inline secret-writing examples from the legacy body.
