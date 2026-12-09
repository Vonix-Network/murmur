# Generated/public artifact acceptance

Generated files, release artifacts, documentation, and public packages require source-to-artifact traceability. Verify exact candidate identity, generated outputs, checksums, packaging contents, version/changelog/license/readme consistency, and clean release-state gates.

Do not publish, tag, deploy, or message from acceptance alone; those are separate owner-authorized effects. A local build artifact is not proof of the CI/published artifact. Re-verify the actual output that users will receive.

Detailed branches: `references/public-generated-artifact-acceptance.md`, `references/post-release-artifact-reverification.md`, and `references/review-loop-and-money-write-ordering.md`.
