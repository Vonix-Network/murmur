# Delivery-Lane Reference

## Scope Pattern

For a delivery-related lane, first inventory the artifact HTTP lifecycle and SSH/SFTP effectors. Establish which surfaces are actually wired before changing code. Treat these as separate contracts:

- artifact link issuance and verification;
- storage-key and remote-path validation;
- tenant ownership/RLS boundaries;
- trust-gate decisions;
- concrete network effectors;
- audit and metering call sites.

Do not infer a live route or effector from a pure helper, a design document, or a schema migration.

## Safe Implementation Pattern

When runtime wiring is absent, implement reusable pure guards and focused offline tests only:

- signed artifact links use a request-time clock;
- an optional TTL selects the documented default, while supplied TTLs are positive and bounded;
- empty signing keys fail closed for both issuance and verification;
- object-store keys reject absolute paths, traversal, backslashes, controls, whitespace, and non-ASCII input;
- tenant checks require exact equality and remain defense-in-depth beside tenant-scoped/RLS queries;
- SSH hosts are syntax-validated before SSRF/DNS validation;
- remote paths are lexically confined beneath a configured absolute root;
- each SFTP operation has its own capability name and requires `act` trust;
- a connection-test endpoint returns an explicit unavailable/false result until a real effector performs the connection.

## Verification Discipline

Use the narrowest checks first, then broaden only after the focused tests pass. For a Rust lane, run the affected module tests, formatting/check-diff checks, full library tests when practical, and the crate build. Run existing adjacent trust-gate tests if the contract is shared. Record exact counts and warnings.

Formatting must be limited to owned files. A repository-wide format check can report unrelated dirty sibling edits; report that distinction instead of reformatting or reverting other work.

## Evidence and Blockers

The final report must distinguish:

- pure helper tests that passed;
- production callers found or not found;
- live network behavior actually exercised or not exercised;
- audit/metering hooks actually connected or not connected;
- parent-owned work intentionally left untouched.

If no route or effector call site exists, document it as an integration blocker. Do not invent routes, migrations, SSH dependencies, audit rows, billing hooks, or success-shaped responses.

## Common Pitfalls

- Changing a helper signature to support an optional default TTL requires updating every focused test call site, including error-path tests.
- Targeted text insertion around formatted test functions can accidentally move a function body outside its declaration. Re-read the affected region and compile immediately after such edits.
- Concurrent broad checks can compile the same crate against an intermediate edit; rerun the final gates after the last edit.
