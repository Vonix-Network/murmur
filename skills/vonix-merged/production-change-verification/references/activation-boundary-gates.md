# Activation boundary gates for dirty production services

Use this reference when an accepted source candidate is being activated against a live service.

## Protected baseline manifests

- Build the independent verifier baseline only from files it is authorized and able to read.
- Exclude protected regular files such as mode `0600` and files below protected mode `0700` directories by explicit rule. Record the rule, exclusion count, manifest digest, and exact expected candidate-diff paths in the successor pin.
- Never copy protected file contents into a verifier packet. If the verifier reports `EACCES`, inspect path/mode metadata only and issue a successor manifest/pin rather than weakening the evidence requirement.
- Recompute the canonical pin digest with top-level `pin_digest` omitted after every pin or manifest metadata change. A copied or stale digest is a blocker.

## Dirty editable-tree activation

Before a restart, inspect the systemd unit, working directory, active artifact, tracked/untracked scope, migration ledger, and live configuration rows. If the unit runs directly from a dirty editable tree, restarting activates unrelated changes. Require either:

1. explicit owner authority for the whole dirty tree; or
2. a clean immutable runtime baseline that stages only the accepted candidate.

A source candidate can be accepted while activation remains blocked by runtime-tree scope.

## Missing live configuration

A code candidate with no live configuration is not a usable feature activation. For configurable user-facing flows, require exact owner-supplied definitions and ordered inputs. Do not invent names, prompts, eligibility policy, or defaults from an ambiguous activation request.

For a DM questionnaire implementation, require at least one question. Capture the exact name/slug, question order, required flags, per-question length bounds, and optional description/intro/completion/timeout settings. Verify the live migration ledger and configuration row counts before mutation; source presence alone does not create a usable `/apply` target.

## Evidence boundary

Acceptance remains separate from effects. A successful migration, restart, command registration, or HTTP response must be followed by live read-back of schema/configuration, service readiness, command identity, and the intended user path. If configuration is still absent, report the code/schema effect separately and do not claim feature activation.
