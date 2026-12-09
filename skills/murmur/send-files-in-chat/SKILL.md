---
name: send-files-in-chat
description: Use when sending a file; emit a trailing MEDIA path.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:send-files-in-chat sha256:399d579b31723f8c; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: always_on, owner, role, verified -->
# Sending files into chat

Verified against this session's final delivery.

## Confirmed working

- Put `MEDIA:<absolute-path>` on its own unformatted line at the end of the message. For multiple attachments, emit one trailing `MEDIA:` line per file in the desired order. Prose paths and invented upload URLs do not attach files.

## Known traps seen this session

- Media URLs from inline upload attempts were hallucinated links with no file behind them; the direct directive path always worked.
- Reply-click ambiguity: a click can land on the conversation wrapper rather than the attachment. Restate the exact path in prose so the manager can re-resolve it before retrying.

## Flow

1. Confirm the requested deliverables exist and the destination is the review thread the user named.
2. For a large review set, attach the key original files inline and package the complete set with a short inventory in a ZIP. Check the archive's member set against the requested scope and run `ZipFile.testzip()` (expect `None`) before claiming the archive is complete. Check attachment size and split cleanly if necessary.
3. Emit the trailing directives for the exact files. A successful local check proves the archive, not receipt in chat; do not claim recipient read-back without evidence.

## Escalation

If a directive path is wrong or unreachable, surface the error in the same message (no silent retry loops) and hand ownership back to Albi.
