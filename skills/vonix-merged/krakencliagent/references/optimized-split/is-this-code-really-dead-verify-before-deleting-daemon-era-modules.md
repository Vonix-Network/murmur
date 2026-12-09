# "Is this code really dead?" — verify before deleting daemon-era modules

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

When the legacy systemd unit is `not-found` (e.g. `krakenagent.service`), it's tempting to declare its entrypoint (`agent/loop.py`) dead and delete/mark-legacy. **Don't, without grepping.**

Verify with TWO greps before any such call:
```bash
grep -rn "from agent.loop\|import agent.loop\|agent.loop import" --include="*.py" . | grep -v __pycache__
grep -rn "TradingLoop\|MainClass" --include="*.py" . | grep -v __pycache__
```

`agent/loop.py` looked dead in this session (old daemon `not-found`), but `agent/__main__.py:182` still imports `TradingLoop` for the foreground `agent run --paper` CLI path documented in the operator runbook, AND `tests/integration/test_maker_routing_e2e.py:222` introspects `agent.loop` for routing predicates. The class-level pitfall: **a defunct systemd unit does not imply the entrypoint module is unused**. CLI tools, integration tests, and ad-hoc dev paths frequently keep "daemon" modules alive.

If both greps come back clean and you've also checked `setup.py`/`pyproject.toml` entry points, *then* it's safe to mark legacy or delete.
