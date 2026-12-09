# Async candidate delivery and interruption recovery

Use this reference when a bounded worker/delegation wave is interrupted, when the owner requests downloadable artifacts, or when candidate work spans source, build, runtime, and user-path gates.

## Terminal-state discipline

1. Treat `interrupted`, timeout, orphan recovery, missing final report, and transport failure as **no worker verdict**.
2. Read the durable transcript/output and inspect the live candidate before retrying. Do not convert partial tool traces or a worker's last claimed step into completion.
3. Preserve the candidate as `candidate_only`, `blocked`, or `verification_blocked` until the missing terminal evidence is regenerated.
4. Re-dispatch only the unfinished bounded scope with the exact current root and successor identity; do not restart a completed lane or blindly repeat the same failing attempt.
5. A fan-out is complete only when every child has a terminal structured result and the parent has reconciled changed paths, artifacts, and blockers.

## Downloadable artifact discipline

When the owner requests a JAR or other artifact before acceptance:

- build or locate the exact primary artifact, never a sources/slim/shadow/merged auxiliary artifact unless explicitly requested;
- copy it to a durable owner-delivery directory without changing the candidate source;
- compute and read back byte size and SHA-256 after copying;
- inspect archive integrity and required metadata before delivery;
- label the artifact `candidate`, `diagnostic`, `unaccepted`, or `accepted` exactly as evidence supports;
- include the exact local path and checksum, but never imply deployment, release, runtime success, or acceptance from download availability;
- if the artifact is a compatibility patch for an unmodified client, keep the client-path gate separate and visible; a downloadable JAR does not satisfy login/relogin or handshake evidence.

## Required report split

Report these independently:

- artifact/package evidence;
- source-set or disposable boot evidence;
- packaged-artifact boot evidence;
- unchanged representative user/client-path evidence;
- independent verifier verdict;
- effect authority and deployment/publication status.

A missing client, unavailable route, interrupted verifier, or unavailable exact-pack reproduction is an explicit blocker, not a reason to downgrade the risk or distribute a green-sounding result.
