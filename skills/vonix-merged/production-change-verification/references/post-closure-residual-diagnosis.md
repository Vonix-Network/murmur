# Post-closure residual diagnosis and safe runtime preflight

Use this reference when a user asks to fix remaining issues after a candidate was accepted and deployed.

## Core distinction

Do not assume the residual is another UI defect or silently reopen the prior candidate. Reopen the live project, acceptance, and handoff records first, then inspect the current public user path and its dependency responses. Classify the result as one of:

1. accepted surface healthy;
2. upstream dependency truthfully unavailable;
3. new defect confirmed.

A clean browser review plus a truthful dependency-unavailable response can be a successful static-surface result with a separately blocked upstream activation.

## Safe sequence

1. Verify the current edge response, service/listener identity, proxy syntax, active artifact hashes, and browser behavior before changing code.
2. Inspect protected configuration structurally only: key presence/absence and safe metadata, never values. Missing protected keys are an owner-secret/provisioning blocker, not a reason to guess, generate, or place credentials in chat, logs, candidate packets, or command arguments.
3. Validate the pinned dependency runtime in a disposable isolated stack using synthetic non-secret values and a separate port, container name, network, and volume. Require compose/config validation, image/artifact identity, health checks, loopback HTTP, and cleanup read-back.
4. Treat synthetic startup as runtime-shape evidence only. It does not prove production credentials, first-run initialization, token validity, content migration, or public publication.
5. Remove every disposable container, volume, network, and temporary secret-bearing test file after the probe, then verify zero leftovers. Never reuse a disposable volume or synthetic secret for production.
6. If runtime validation passes but protected production inputs or owner setup are absent, stop with a concrete owner blocker. Keep the public fail-closed response intact; do not activate services, restart production, publish content, alter DNS, or weaken the error state merely to make the page appear complete.
7. When the owner supplies the missing action, create a new production candidate/effect packet with fresh pin, gates, independent review, backup, and post-effect user-path verification. Never reuse static acceptance as proof of a new backend effect.

## Evidence packet

Record:

- live edge/API response and exact status/body shape;
- service/listener/proxy identity;
- protected-key presence results without values;
- disposable runtime image digests, health, loopback status, and cleanup read-back;
- exact owner blocker and secure next action;
- effects performed or explicitly withheld.
