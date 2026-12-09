# Subagent parallelism

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

`delegate_task tasks=[...]` up to 3 leaf children. Use when components are independent (cron edit, planner LLM-ify, test scaffold). Pattern: parent writes foundation, dispatches 3 workers for independent slices, then does watcher integration + restart + verification itself.

**After every kwarg-add task: grep the construction site.** Subagents land the *receiver* and pass tests (default-None plumb-through) but routinely leave the *caller* unwired. Production stays silent until the parent closes the wire.
```bash
grep -rn "ExecutionEngine(\|TradingLoop(\|<NewClass>(" agent/ watcher/ scripts/
```
