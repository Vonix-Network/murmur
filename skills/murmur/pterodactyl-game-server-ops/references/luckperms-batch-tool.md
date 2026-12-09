# LuckPerms/VSU one-shot fleet audit

`scripts/fleet_audit.py` performs one bounded, read-only invocation that combines:

- panel/server discovery with pagination and qualified `panel:id` selectors;
- current resource state, so a user-reported offline state is checked rather than assumed;
- allowlisted mod and directory metadata;
- existing LuckPerms YAML/JSON group artifacts for `default`, `admin`, and `owner`;
- fixed LuckPerms console queries on freshly confirmed running servers, using a log boundary per command;
- policy evaluation for ordinary default VSU nodes and privileged nodes;
- deterministic JSON or concise human output.

The default policy intentionally does **not** grant `vsu.command.utility` to `default`.
That node is recorded as `rank-grant-later` with no invented purchased-rank name.
The tool does not decide or apply a purchased-rank assignment.

## Examples

```bash
cd /root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts
python3 fleet_audit.py --target 01a15f29 --format human
python3 fleet_audit.py --target pterodactyl:01a15f29 --console never --json
python3 fleet_audit.py --target 01a15f29 --compare pterodactyl2:abcd1234 --format json
```

If `--compare` is omitted, every other non-excluded server is included. An
unqualified ID that exists on multiple panels is rejected as ambiguous.

## Safety behavior

- `--apply` is deliberately rejected before panel discovery or any HTTP call.
- Arbitrary console commands are not accepted by the CLI.
- Console transport acknowledgement is separate from execution evidence.
- Stale/rotated logs, no output, unmatched output, timeout, and unavailable
  artifacts are reported as incomplete rather than treated as success.
- Raw API keys, signed URLs, bearer values, full logs, and full configs are
  not emitted.
- This audit tool is not an apply tool. Any later mutation requires a separate
  owner-authorized, backup/read-back-gated operation.

## Exit codes

`0` compliant evidence, `1` confirmed policy drift, `2` usage/policy error,
`3` target/comparison selection error, `4` incomplete evidence, `5` safety
refusal, `70` internal error.

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_*.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 fleet_audit.py --help
```
