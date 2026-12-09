<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Proving a fix against real data, not a fixture

The gate that matters is not "a test exists" but "the test uses the bytes the
server will actually send". A hand-written fixture omits exactly the nulls, odd
casing and camelCase keys that cause the failure.

Pull the real value and parse that string:

```bash
psql -At -c "SELECT buttons FROM discord_ticket_panels WHERE id=1" > /tmp/live.json
cargo run --example livepanel    # parses /tmp/live.json, asserts the counts
```

A one-shot `examples/` binary is the cheapest harness for this: it links the real
crate type, takes the real payload, and can assert structure (`len() == 5`,
`form.len() == 1`) that a fixture-based unit test would have got wrong in the same
way the code did. Delete it after, or keep it as a regression check.
