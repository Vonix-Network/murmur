<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## Industry-Grade Overlay

Use these primary sources as review anchors; they guide controls but do not replace repository-specific evidence:

- **Reliability and release:** Google SRE requires measurable service objectives and describes error budgets as an input to release decisions. Its release-engineering guidance calls for reproducible, automated builds, repeatable releases, canarying, and rollback strategies. Apply these to every autonomous repair or deployment loop.
- **Secure development:** NIST SP 800-218 SSDF v1.1 is the secure-software-development baseline. OWASP ASVS provides testable web-security requirements and is suitable for application verification and procurement/security acceptance criteria. Map each applicable requirement to a deterministic gate; do not cite framework adoption as proof.
- **Tenant isolation:** PostgreSQL row security is default-deny when enabled without an applicable policy; table owners normally bypass policies unless `FORCE ROW LEVEL SECURITY` is used. Use separate roles, explicit policies, negative cross-tenant tests, and privilege review.
- **Supply chain:** SLSA provides a framework for artifact provenance and verification. Record source identity, build inputs, builder, artifact digest, provenance/attestation availability, and verification result; fail closed when the release cannot be tied to its reviewed source.
- **SaaS architecture:** The AWS SaaS Lens is a multi-tenant design and review reference. Evaluate tenant isolation, onboarding/lifecycle, operational visibility, fairness/noisy-neighbor controls, and failure domains independently of cloud vendor choice.
- **Money paths:** Stripe documents idempotency keys for safe retries, recommends high-entropy non-sensitive keys, and documents duplicate-event handling plus signature/timestamp verification for webhooks. Apply equivalent idempotency and replay controls to every provider or billing integration.

Research anchors:

```text
https://sre.google/sre-book/service-level-objectives/
https://sre.google/sre-book/release-engineering/
https://csrc.nist.gov/pubs/sp/800/218/final
https://owasp.org/www-project-application-security-verification-standard/
https://www.postgresql.org/docs/current/ddl-rowsecurity.html
https://slsa.dev/spec/v1.0/
https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/saas-lens.html
https://docs.stripe.com/api/idempotent_requests
https://docs.stripe.com/webhooks
```
