# Player-visible tools and progress

Use this for Nyx Discord turns that may take more than a brief response.

## Procedure

1. Inspect the actual active engine and deployment target first. Read the live unit and repository; do not assume the documented `/opt/nyx` path or a service name is present on the host.
2. Create one short progress message on the first update, edit that same message for later tool rounds, and replace it with the final answer in place. Throttle and coalesce updates to stay within Discord's edit budget.
3. Humanize tool identifiers (`vonix_wiki_search` → `searching the wiki`). Never expose raw tool IDs, arguments, secrets, internal paths, or transport errors to players.
4. Bind the reporter to the individual turn/task, not shared pipeline state, so concurrent turns cannot write into one another's message.
5. Keep progress cosmetic: a failed progress post/edit must not discard the final answer; post the answer normally if no progress message exists.

## Candidate verification

For the Rust implementation, run:

```bash
cargo test -p nyx-core -p nyx-discord -p nyx-agent
cargo fmt --all -- --check
cargo run -p nyx-cli --example progress_sim
```

The simulation must demonstrate one created message, in-place edits, and the final answer replacing the progress block. Passing source tests is candidate evidence only; verify deployment and live behavior separately.

## Pitfalls

- Do not infer production behavior from source presence or a green build; the deployed unit and target path are separate evidence.
- Do not use a shared pipeline-level progress field; concurrent turns race and update the wrong Discord message.
- Do not stream every intermediate status as a new message; channel noise and edit limits make the result less legible and can rate-limit the bot.
