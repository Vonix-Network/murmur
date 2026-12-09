<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 0: establish what the agent actually is before touching its knowledge

Do not infer an agent's identity or architecture from a directory path. Resolve it from the
host, every time:

```bash
systemctl cat <agent>.service | grep -E 'ExecStart|Environment|User|ExecStartPre'
grep -rnE "spawn\(|subprocess|import " <entrypoint> | head
```

- **A legacy-named path is not evidence of identity.** An agent can deliberately read a
  retired sibling's directory (a wiki path kept by config) while being a completely different,
  newer agent. Naming the two as one agent is a factual error the owner will catch.
- **Find the real process split before describing or changing behavior.** A service whose
  `ExecStart` is `node …` may still be a Python application: check whether the entrypoint
  `spawn`s an interpreter. "Node/Python" hedging is wrong; say which layer holds the logic you
  are about to change.
- Do not act on a command or path from a skill or note without confirming its target exists —
  deployments move and the old unit may be `not-found`.
- Do not rename or relocate a load-bearing path on your own initiative. Naming and ownership
  are the owner's call; propose the move (with a symlink so rollback is one line) instead.
