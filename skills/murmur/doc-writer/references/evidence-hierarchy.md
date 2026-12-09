<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Evidence hierarchy

Prefer evidence in this order:

1. Active entrypoint/router/build/runtime wiring.
2. Handler behavior, including explicit unavailable/synthetic/success-without-effect paths.
3. Schema and migrations.
4. Tests executed during the assessment.
5. Deployment manifests and operator automation actually exercised.
6. Current docs and worker notes only as claims to verify.

Historical status reports often lag source. Never copy their blocker list without checking current HEAD. Conversely, source presence does not prove deployed or external behavior.
