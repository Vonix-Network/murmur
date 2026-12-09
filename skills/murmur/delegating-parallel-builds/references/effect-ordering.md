# Effect ordering

Use this branch when a build wave touches money, billing, credentials, deployment, publishing, production, irreversible migration, deletion, or user messaging. Load `evidence-gated-agent-orchestration` before consequential work.

Separate candidate creation, independent read-only verification, Hermes acceptance, and named owner effect authority. Order backup/read-back and rollback gates before the effect. Never let a green build, accepted candidate, worker report, or verifier prose authorize the effect.

Detailed branch: `references/parent-live-verification-money-path-first.md` and `references/review-loop-and-money-write-ordering.md`.
