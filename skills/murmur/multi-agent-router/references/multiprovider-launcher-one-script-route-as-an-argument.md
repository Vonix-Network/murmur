<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Multi-provider launcher: one script, route as an argument

When the same CLI must serve two providers, do not duplicate wrappers with embedded keys. Use
one launcher that takes the route as its first argument, reads the credential out of the Hermes
provider config at launch, and `exec`s the binary with it exported to the child only:

```bash
# claude-route <g0i|routera> [claude args...]
export ANTHROPIC_BASE_URL="$BASE_URL"          # no trailing /v1
 export ANTHROPIC_AUTH_TOKEN="$API_KEY"
export ANTHROPIC_API_KEY="$API_KEY"            # set both: builds differ in which they read
```

Run the model/provider family preflight first and refuse on mismatch — a Claude model on a
`codex_responses` provider still answers but silently loses prompt caching. Keep the two
provider configs as separate inert entries and never invoke a provider the owner has not
authorized for the task.
