# SOL review lane on g0i_codex (non-Routera)

The Routera-based SOL recipes in this skill are inactive under the owner's provider exclusion.
This is the route that works: the Codex client against the **G0I Codex** provider, which needs
no Routera involvement.

## Launcher

`~/.local/bin/codex` is a symlink to a launcher that sets `CODEX_HOME` to the project Codex
home and injects the approved G0I credential into the child environment only (never argv,
never a token file). Call it with an explicit model and provider:

```bash
export CODEX_HOME=/home/pargon/.hermes/profiles/oro/work/projects/zeon/codex-cli-r1/home
export G0I_CODEX_API_KEY=$(python3 -c "import yaml;print(yaml.safe_load(open('/home/pargon/.hermes/profiles/oro/config.yaml'))['providers']['g0i_codex']['api_key'])")

codex exec -m gpt-6.1-sol \
  -c model_provider=g0i_codex \
  -c model_reasoning_effort=high \
  -s read-only --skip-git-repo-check --ephemeral \
  -C /absolute/candidate \
  -o /absolute/VERDICT.md \
  "$(cat /absolute/review-brief.md)" > /absolute/review.log 2>&1
```

## Verified model ids

All three answered a fixed-marker probe on `g0i_codex` with the correct banner
(`model: <id>` / `provider: g0i_codex`):

- `gpt-6.1-sol`
- `gpt-6-sol`
- `gpt-5.6-sol`

Probe each before a long review; a model that answers a marker is not proof it will produce a
substantive verdict, but a model that fails the marker is proof the lane is dead.

## What a good SOL brief asks for

SOL's value is adversarial reading, so write the brief to attack the claim, not to restate the
change:

- Give it the exact candidate path and tell it what the author **claims** (test counts,
  mutation proofs, "the boundary holds"). Label those claims as claims.
- Name the specific bypass families to try — mixed-case keys, unicode escapes, deep nesting,
  values rather than keys, near-miss spellings.
- Ask what a future regression would look like that **no current test would catch**. This is
  the single most productive question; it converts test names into a coverage argument.
- Ask which design choice is wrong and why, not just whether it compiles.
- Require `VERDICT: PASS` / `VERDICT: FAIL` as the last line and per-area dispositions.

## Reconcile the verdict, do not launder it

A FAIL that names a real defect is the deliverable. Verify its top findings against source
before acting — in practice the highest-severity findings reproduce (a validator that checks
keys but not values; a tool registered `unconfigured()` with no production bind site; a
`replace` flag stored through a map that collapses duplicates) while some design opinions are
arguable. Fix the reproduced ones, revert the affected items to DEFECTIVE in the ledger, and
say plainly that the earlier self-reported pass was wrong.

Do not treat "the review FAILED" as "the work is worthless": the deterministic gates and the
non-defective pieces usually stand. The review's job is to find what the gates could not.
