# Researcher / KB-Skill Manager Packet

## Reusable contracts

- Source boundary: validate public/derived provenance and produce a pending candidate with `scrubbed: false`; do not claim fetch or promotion.
- Privacy boundary: queue -> fresh scrub -> residue scan -> dedup hash -> curator global insert. Never trust a caller's scrubbed flag.
- Queue boundary: reject malformed/unsupported rows before global work; mark scrubbed-review only after promotion approval; mark promoted only after the global adapter returns success or idempotent duplicate; call retry/release after write failure.
- Scratch boundary: use a context manager with unconditional cleanup and reject tenant homes/shared secret roots.
- Training boundary: platform-only Researcher packet stays outside tenant template skills; tenant packets explicitly separate stable facts from volatile research and include prohibitions, escalation, tool/trust, examples, and offline invariants.
- Pricing boundary: resolve aliases to an existing global catalog id, return no copied price, and fail closed when the row is absent. For the Tecton packet: `luna -> gpt-5.6`.

## Verification checklist

```text
python3 -m pytest tests/test_promote.py -q
python3 -m pytest tests/test_researcher_pipeline.py -q
python3 -m pytest tests/ -q
python3 -m py_compile researcher/promote.py researcher/sources.py researcher/queue.py researcher/scratch.py researcher/model_binding.py tests/test_promote.py tests/test_researcher_pipeline.py
git diff --check -- tenant-runtime/researcher tenant-runtime/templates/skills docs/researcher-agent.md docs/shared-learning-layer.md docs/platform-knowledge-skill-manager.md tenant-runtime/tests/test_promote.py tenant-runtime/tests/test_researcher_pipeline.py
```

Expected evidence is test output and clean exit codes. Offline results do not prove live HTTP, Postgres, scheduler, provider, billing, or deployment integration; report those as explicit parent-owned blockers.
