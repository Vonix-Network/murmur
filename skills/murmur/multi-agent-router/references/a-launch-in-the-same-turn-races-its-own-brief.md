<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## A launch in the same turn races its own brief

Writing the brief file and launching a `--query-file` reader in one turn can start the
reader before the write is durable: `cannot read --query-file <path>: No such file`. Write
the brief, then launch, guarding the launch on the file's existence and echoing its size:

```bash
test -f "$P/BRIEF.md" && echo "BRIEF_PRESENT $(wc -c < "$P/BRIEF.md")"
```
