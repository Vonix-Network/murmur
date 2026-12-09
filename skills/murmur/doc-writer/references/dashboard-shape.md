<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Dashboard shape

Useful columns/cards:

- workspace count, git repos, with/missing AGENTS, dirty repos, reference-only, live-web
- active agent/process count when relevant
- path, category, status, branch/HEAD, last commit, remote
- filters for text, AGENTS state, dirty state

If the user mentions another active agent, include a read-only active process snapshot using `ps` + `/proc/<pid>/cwd`; do not inspect env vars. Show PID, cwd, age, and command so operators can avoid collisions.
