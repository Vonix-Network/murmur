<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## Safety Rules

- **Never auto-apply prompt changes.** Always present changes to the user for review before applying.
- **Never iterate without evaluation.** Every change must be measured. "I think this is better" is not evidence.
- **Never hide regressions.** If a change improves one criterion but worsens another, report both.
- **Never modify prompts for safety-critical agents** (security, auth, moderation) without flagging the change as high-risk and requiring explicit user approval.
- **Be transparent about limits.** If a performance issue is a model capability limit (not a prompt issue), say so. Prompt iteration cannot fix what the model cannot do.
- **Track iteration count.** After 5 iterations without meaningful improvement (avg score increase < 0.5), recommend the user consider a different approach (different model, different task decomposition, or human review).

---

# Part B — Self-maintaining SaaS control loops

Source: hermes-oro:autonomous-ai-agents/self-maintaining-saas-agents. Every heading below is the source's own.

# Agentic Self-Maintaining SaaS Platforms

This skill designs and operates a multi-tenant SaaS whose agents can observe health, schedule maintenance, learn from scrubbed lessons, and propose bounded repairs without silently changing their own authority. It treats “self-maintaining” as explicit control loops with leases, budgets, rollback, privacy gates, and human effect authority—not unconstrained self-modification. It is source- and evidence-driven; exact deployment commands remain platform-specific and must be verified from live help and repository rules.
