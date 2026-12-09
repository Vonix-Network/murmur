# External Minecraft-agent repository review

Use this reference when an owner asks whether a public Minecraft-agent, MCP, Mineflayer, or bot repository is useful to Vonix. It records the durable review pattern and the evidence classes that matter; it is not an endorsement of any one repository.

## Review packet

- Pin the repository to the exact default-branch HEAD.
- Capture description, language, license, dependency manifests, test inventory, and recent commit state.
- Read README/research notes, then trace the real path:
  `agent/MCP → bridge/API → Mineflayer/server runtime → persistence → tests`.
- Distinguish feature claims from exercised behavior.

## Lightweight gates

After installing only declared dependencies where feasible:

```text
1. dependency/setup result
2. language syntax checks
3. canonical test command
4. simulator or e2e smoke path
5. security/contract inspection
```

Do not hide setup failures. If the first test run fails because dependencies are absent, install the declared dependencies and rerun. Report the final result, not the initial environment error. If tests then expose repository defects, preserve those as confirmed findings.

A simulator can prove MCP/tool wiring and deterministic state transitions, but it does not prove Mineflayer physics, real server permissions, combat safety, version compatibility, or production readiness.

## Security questions

Check all of these explicitly:

- Does the bridge bind only to localhost by default?
- Is bridge/API authentication present?
- Can direct bridge callers bypass Python/MCP policy?
- Are arbitrary slash-command, RCON, creative, fill, kill, teleport, or player-targeting actions exposed?
- Are destructive actions bounded by area, world identity, dry-run, approval, and read-back verification?
- Are secrets kept out of logs, examples, and network payloads?
- Are persistent plans, skills, and memory scoped to server/world identity and written atomically with schema/version handling?
- Are cancellation and stop paths real, bounded, and tested?

## Recommendation shape

Use four sections:

1. **Use now** — concepts or low-risk components with direct value.
2. **Learn from** — architecture patterns worth adapting, such as domain-level tools, checkpointed plans, blueprint-first building, world memory, bounded recovery, cancellation, and simulation-backed tests.
3. **Do not adopt directly** — missing auth, bypassable policy, arbitrary commands, optimistic simulation, unsafe persistence, or absent runtime evidence.
4. **Ranked extraction order** — simulator/contracts first; then bridge boundary; then plan/memory; then blueprint dry-run/read-back; then bounded autonomy.

End with a fail-closed verdict: a prototype may be valuable as a reference while remaining unsuitable as a production control plane.

## Known review receipt

For `Kevin-Liu-01/Minecraft-Agent`, the repository was pinned at `6e4d52af1e03cf6c2c9a7d697f06fb5a66650558`. Node syntax passed. After declared Python and Node dependencies were installed, the suite reported `3 passed, 2 failed`: one missing `os` import in `run_sim.py`, and one MCP e2e contract mismatch where the test expected JSON but `mine_resource` returned compact text. `npm audit` reported 9 vulnerabilities (5 moderate, 4 high) at review time. These are historical evidence for the review method, not permanent claims about the repository's current state.
