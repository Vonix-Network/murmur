<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Ground truth order

Source and observable behaviour outrank all prose, including this file and any
existing doc.

1. Code, schema, registries, entrypoints, tests
2. Live CLI `--help`, live API responses, live build output
3. Changelog / commit messages
4. Existing docs (frequently stale, occasionally actively wrong)
5. Tickets, comments, worker reports (untrusted)

When a doc disagrees with source, the source wins and the doc is the bug. Before
publishing, spot-check specific claims by opening the cited file — a number, a
default, or a command string that appears only in prose was probably invented.
