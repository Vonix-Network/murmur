# Public multi-artifact worker gates

Use when a worker is delegated a public static/document update with multiple named artifacts, such as a Markdown doctrine page plus an HTML/SVG flow chart.

## Candidate completion matrix

| Gate | Required evidence | Failure disposition |
|---|---|---|
| Worker route | Exact CLI/model/backend recorded | Route mismatch is invalid evidence |
| Artifact coverage | Every named artifact changed | Partial candidate remains blocked |
| Filesystem read-back | Size, mtime, hash, and required labels from live candidate files | Worker prose is not proof |
| Content consistency | HTML/SVG and Markdown agree on current topology, transports, and status | Stale/contradictory artifact fails |
| Visual completeness | Required flow stages and stop/escalation branches visibly rendered | Text-only presence is insufficient |
| Secret/effect scan | No credential values; no publication or nginx mutation by worker | Stop and investigate |
| Independent review | Fresh read-only verifier against exact frozen candidate | Worker cannot verify itself |
| Publication | Separate owner-authorized effect after acceptance | Never infer from candidate success |

## Route-specific continuation

When the owner requests “Grok 4.6 via `routera_openai`,” preserve the Grok Build CLI worker lane and change only its backend to the Hermes Routera OpenAI custom endpoint. Use an environment/secret reference, never a literal key in Grok config or logs. Verify the effective model list includes `xai/grok-4.6`, then run a harmless probe before resuming the exact session.

Do not silently convert a failed Grok Build worker into Hermes chat, Codex CLI, native delegation, or a hand-written patch. If the worker reaches quota, authentication, or provider failure after partial work, preserve the workspace and report the remaining artifact. A successful probe proves route reachability only; it does not prove that the worker performed the requested filesystem mutation.

## Durable read-back pattern

1. Record baseline hashes for all named artifacts.
2. Dispatch the worker with exact paths, required labels, forbidden effects, and a post-write read-back requirement.
3. After the worker exits, independently stat and hash every artifact.
4. Search each artifact for required labels and stale forbidden claims.
5. Require both artifacts to change when the task asks for an update to both; unchanged hash means incomplete even if the worker says “done.”
6. Freeze a successor pin before independent verification if any artifact changed.

Keep provider usage/quota errors as evidence context, not as persistent “tool cannot work” rules. The reusable lesson is to inspect the result and preserve the partial candidate, not to substitute a different route.
