# Curator, tenant-training, and banner acceptance pattern

Use this class-level pattern for an R3 change spanning tenant learning, the platform curator, and public UI.

## Privacy and queue boundary

- Pin scope before protected inspection. Read only provisioned tenant identity metadata and explicit `learning/outbound/*.json` candidates; never scrape sessions, memory, logs, credentials, or arbitrary profile files.
- Validate tenant identity as a UUID from provisioned metadata and insert it into the promotion queue transactionally. Keep accepted source files in outbound until the enqueue transaction commits.
- Reject symlinked tenant roots, intermediate `learning`/`outbound`/`processed` directories, and candidate files before reads or moves. Recheck confinement at finalization to cover path replacement between scan and move.
- Fail closed when scrubbing changes the payload, residue remains, schema is invalid, or the queue entry does not carry an explicit `scrubbed=true` invariant.

## Model and curator boundary

- Require the exact approved catalog model and route at runtime; do not treat a legacy alias as sufficient proof of the intended model.
- Luna is a judgment layer, never the privacy boundary. Re-run residue and schema validation on every model-generated merge title/body before updating global KB rows.
- Keep tenant-private memory and operational knowledge in the tenant home; only generalized outbound candidates may enter global KB promotion.

## Verification sequence

1. Run the relevant local matrix: tenant tests, control-plane tests, panel tests, dashboard typecheck/build, bot self-test, static checks, and launch audit.
2. Use a narrow Routera Sol brief listing only the relevant source files and explicit checks. A broad repository read can exhaust the verifier window before it returns a verdict.
3. Require Sol to be read-only and return a clear `ACCEPT`, `REJECT`, `ESCALATE`, or `OPERATOR_ACTION_REQUIRED` verdict with evidence.
4. Treat launch-audit `blocked` results as external evidence gaps—not implementation failures, and not permission to claim launch readiness.
5. Report candidate acceptance separately from deployment, publishing, migration, billing, credential, or other effect authority.

## UI evidence

For affiliate or marketing UI, verify the exact destination URL, `rel="noopener noreferrer sponsored"`, dismissal persistence scope, rendering on every requested route, and explicit 44px minimum CTA/dismiss controls in source and a real browser. Rebuild after UI changes; a preview server started before the build can serve stale output, so use a fresh preview port rather than trusting an old process.
