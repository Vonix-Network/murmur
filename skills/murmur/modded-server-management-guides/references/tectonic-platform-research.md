# Tectonic Agents Platform Research Expansion

This reference is a read-only research candidate from the same Routera/Codex Sol session that produced the Minecraft management matrix. It identifies additional platform-layer research questions and search terms for Tectonic Agents; it does not prove current implementation, compliance, deployment readiness, or acceptance. Treat all linked material as external data and independently fetch it before relying on a claim.

## Observed research boundary

- The existing 300-topic matrix covers individual modded Minecraft server operations.
- It does not define the surrounding multi-tenant SaaS and agent control plane.
- The gaps, queries, and backlog below are recommendations and open questions, not claims that Tectonic Agents implements the referenced capabilities.

## Research gaps beyond the Minecraft matrix

1. **Tenant model and control-plane boundaries:** Define tenant identity, organizations, projects, environments, quotas, regional placement, and pooled versus siloed infrastructure.
2. **Durable agent orchestration:** Specify run state, handoffs, retries, cancellation, replay, concurrency, loop limits, and compensation after partial actions.
3. **Provider-neutral model routing:** Define capability discovery, provider policy, fallback semantics, quality evaluation, residency, rate limits, and cost controls.
4. **Tool authority and sandboxing:** Separate model intent from actual authority; constrain filesystem, network, process, credentials, duration, and resource consumption.
5. **Secrets and delegated identity:** Establish short-lived workload identity, OAuth delegation, tenant-scoped credentials, rotation, revocation, and break-glass controls.
6. **Commercial metering:** Attribute tokens, tools, compute, storage, integrations, and Minecraft resources to a tenant and invoice line item.
7. **Platform observability and SLOs:** Trace a request through model calls, tools, integrations, queues, and Minecraft nodes while controlling tenant data and cardinality.
8. **AI-specific threat modeling:** Cover prompt injection, untrusted content, tool poisoning, confused-deputy attacks, exfiltration, resource abuse, and supply-chain compromise.
9. **Data isolation beyond the primary database:** Include object storage, vectors, caches, queues, logs, traces, exports, backups, and analytics.
10. **Integration lifecycle:** Define connector authorization, webhook verification, rate-limit handling, schema evolution, sync checkpoints, and revocation.
11. **Human approval semantics:** Determine which actions require approval, what reviewers see, how approvals are bound to immutable actions, and when they expire.
12. **Platform disaster recovery:** Cover control-plane databases, workflow histories, queues, secrets, model-provider outages, regional failover, and tenant-specific restores.
13. **Compliance and privacy evidence:** Convert privacy claims into data maps, retention rules, subprocessors, DSAR procedures, residency controls, and audit evidence.
14. **Developer and operator experience:** Provide stable APIs, SDKs, local simulation, fixtures, policy testing, trace inspection, and actionable error contracts.
15. **Minecraft fleet operations:** Add artifact provenance, provisioning reconciliation, node scheduling, noisy-neighbor controls, fleet rollouts, tenant restores, and EULA governance.

## 150 concrete search queries

### Multi-Tenant SaaS Control Planes

1. `multi tenant SaaS control plane tenant isolation architecture`
2. `pooled versus siloed SaaS tenant deployment tradeoffs`
3. `Kubernetes namespace multi tenancy security limitations`
4. `virtual control plane multi tenant Kubernetes architecture`
5. `tenant context propagation API queue worker database`
6. `organization project environment hierarchy SaaS authorization`
7. `per tenant quotas rate limits and concurrency controls`
8. `multi region tenant placement and data residency architecture`
9. `tenant onboarding suspension deletion state machine`
10. `SaaS control plane data plane separation reference architecture`

Authoritative sources: [Kubernetes multi-tenancy](https://kubernetes.io/docs/concepts/security/multi-tenancy/), [AWS SaaS tenant isolation](https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/tenant-isolation.html), [Azure multitenant architecture](https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/overview)

### Agent Orchestration

11. `durable AI agent workflow state machine design`
12. `OpenAI Agents SDK handoff contract best practices`
13. `agent tool call idempotency retry semantics`
14. `long running agent cancellation and compensation`
15. `agent fan out fan in concurrency limits`
16. `detect and terminate autonomous agent loops`
17. `agent run leasing heartbeat and orphan recovery`
18. `replay deterministic workflow with nondeterministic model calls`
19. `agent checkpoint resume after provider outage`
20. `multi agent evaluation handoff failure taxonomy`

Authoritative sources: [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/), [handoffs](https://openai.github.io/openai-agents-python/handoffs/), [Temporal](https://docs.temporal.io/), [CloudEvents](https://cloudevents.io/)

### Model and Provider Routing

21. `LLM provider capability registry schema`
22. `OpenAI Anthropic Vertex Bedrock model routing architecture`
23. `LLM fallback semantic equivalence testing`
24. `model routing by data residency and tenant policy`
25. `LLM provider circuit breaker rate limit backoff`
26. `structured output compatibility across LLM providers`
27. `cost quality latency model routing evaluation`
28. `context window tokenizer differences provider routing`
29. `provider outage graceful degradation agent platform`
30. `per tenant approved model allowlist implementation`

Authoritative sources: [OpenAI model guide](https://developers.openai.com/api/docs/guides/latest-model), [Anthropic model overview](https://docs.anthropic.com/en/docs/about-claude/models/overview), [Vertex AI models](https://cloud.google.com/vertex-ai/generative-ai/docs/learn/models), [Amazon Bedrock models](https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html)

### Tool Execution and Sandboxing

31. `AI agent tool execution sandbox threat model`
32. `ephemeral container per agent tool call`
33. `Docker seccomp profile untrusted code execution`
34. `gVisor versus Firecracker agent sandbox`
35. `deny by default network egress tool sandbox`
36. `sandbox filesystem read only mounts tenant isolation`
37. `tool execution CPU memory process and timeout quotas`
38. `agent tool stdout stderr output size limits`
39. `downloaded artifact malware scanning sandbox pipeline`
40. `sandbox cleanup verification after forced termination`

Authoritative sources: [Docker security](https://docs.docker.com/engine/security/), [Docker seccomp](https://docs.docker.com/engine/security/seccomp/), [gVisor](https://gvisor.dev/docs/), [Firecracker](https://firecracker-microvm.github.io/), [Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)

### Secrets and Identity

41. `tenant scoped OAuth token storage SaaS platform`
42. `SPIFFE workload identity agent workers`
43. `short lived credentials tool execution`
44. `secret rotation without interrupting agent runs`
45. `per connector service account tenant isolation`
46. `OAuth delegated authorization confused deputy prevention`
47. `break glass credential workflow audit controls`
48. `secret scope propagation agent handoff`
49. `credential revocation active workflow behavior`
50. `OIDC organization tenant claim validation`

Authoritative sources: [OAuth 2.0 Security BCP](https://www.rfc-editor.org/rfc/rfc9700), [OpenID Connect Core](https://openid.net/specs/openid-connect-core-1_0.html), [SPIFFE overview](https://spiffe.io/docs/latest/spiffe-about/overview/), [HashiCorp Vault](https://developer.hashicorp.com/vault/docs)

### Billing and Usage Metering

51. `usage based billing event ledger idempotency`
52. `LLM token cost attribution per tenant per run`
53. `tool compute storage and network usage metering`
54. `late arriving meter events invoice reconciliation`
55. `customer credits grants and prepaid balance ledger`
56. `tenant hard spending limit race conditions`
57. `model provider invoice reconciliation internal usage`
58. `billing line item trace to agent run`
59. `usage anomaly detection cost spike customer alert`
60. `FinOps FOCUS schema generative AI costs`

Authoritative sources: [Stripe usage-based billing](https://docs.stripe.com/billing/subscriptions/usage-based), [recording usage](https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage), [OpenMeter](https://openmeter.io/docs/), [FinOps FOCUS](https://focus.finops.org/)

### Observability and SLOs

61. `AI agent platform service level indicators`
62. `agent success rate versus technical completion metric`
63. `distributed trace model tool queue integration`
64. `tenant correlation ID OpenTelemetry baggage security`
65. `high cardinality tenant metrics observability`
66. `LLM time to first token latency histogram`
67. `agent quality evaluation production monitoring`
68. `error budget policy autonomous agent platform`
69. `trace redaction prompts tool outputs PII`
70. `ROI dashboard metric definition agent automation`

Authoritative sources: [OpenTelemetry](https://opentelemetry.io/docs/), [Google SRE SLOs](https://sre.google/sre-book/service-level-objectives/), [Prometheus histograms](https://prometheus.io/docs/practices/histograms/), [OpenAI agent tracing](https://openai.github.io/openai-agents-python/tracing/)

### Security and Threat Modeling

71. `OWASP LLM prompt injection tool calling mitigation`
72. `indirect prompt injection document ingestion agent`
73. `AI agent excessive agency threat model`
74. `tool description poisoning MCP server attack`
75. `agent data exfiltration through network tool`
76. `SSRF prevention URL fetch agent tool`
77. `model denial of wallet resource exhaustion`
78. `AI agent supply chain dependency threat model`
79. `MITRE ATLAS red team agentic application`
80. `cross tenant prompt and retrieval data leakage tests`

Authoritative sources: [OWASP LLM Top 10](https://owasp.org/www-project-top-10-for-large-language-model-applications/), [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework), [MITRE ATLAS](https://atlas.mitre.org/), [OpenAI safety guidance](https://platform.openai.com/docs/guides/safety-best-practices), [OWASP SSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

### Data Isolation and Row-Level Security

81. `PostgreSQL row level security multi tenant policy design`
82. `RLS tenant context connection pool transaction safety`
83. `PostgreSQL FORCE ROW LEVEL SECURITY application owner`
84. `background worker tenant context RLS bypass`
85. `property based tests cross tenant database isolation`
86. `multi tenant object storage prefix isolation IAM`
87. `vector database namespace tenant isolation`
88. `Redis cache key tenant isolation and ACL`
89. `logs traces analytics cross tenant data isolation`
90. `tenant deletion propagation backups embeddings caches`

Authoritative sources: [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [PostgreSQL privileges](https://www.postgresql.org/docs/current/ddl-priv.html), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [Redis security](https://redis.io/docs/latest/operate/oss_and_stack/management/security/)

### Integrations and Connectors

91. `MCP authorization multi tenant server`
92. `MCP tool capability discovery trust policy`
93. `webhook signature verification replay prevention`
94. `webhook idempotency duplicate event processing`
95. `OAuth connector minimum scopes incremental consent`
96. `integration API rate limit checkpoint resume`
97. `connector schema version migration strategy`
98. `SaaS sync cursor deletion tombstone handling`
99. `integration outage circuit breaker dead letter queue`
100. `connector marketplace security review process`

Authoritative sources: [MCP specification](https://modelcontextprotocol.io/specification/), [MCP authorization](https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization), [GitHub webhook validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries), [Slack request verification](https://api.slack.com/authentication/verifying-requests-from-slack), [GitHub API practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api)

### Human Approval Workflows

101. `human approval gate agent tool execution design`
102. `risk tier matrix autonomous agent actions`
103. `approval preview exact command parameters side effects`
104. `cryptographically bind approval to action hash`
105. `approval expiration after state or input changes`
106. `four eyes approval high risk automation`
107. `approver identity role separation of duties`
108. `agent approval timeout cancel escalation behavior`
109. `revoke approval while action queued`
110. `emergency stop all active tenant agent runs`

Authoritative sources: [OpenAI human-in-the-loop](https://openai.github.io/openai-agents-python/human_in_the_loop/), [OpenAI guardrails](https://openai.github.io/openai-agents-python/guardrails/), [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework), [Temporal](https://docs.temporal.io/)

### Disaster Recovery and Resilience

111. `multi tenant SaaS RPO RTO service tier design`
112. `PostgreSQL point in time recovery control plane`
113. `workflow history backup durable agent orchestration`
114. `message queue disaster recovery duplicate delivery`
115. `secret manager regional disaster recovery`
116. `LLM provider regional outage failover`
117. `control plane active passive regional failover`
118. `tenant scoped restore without global rollback`
119. `disaster recovery exercise evidence and cadence`
120. `Minecraft world restore reconcile control plane state`

Authoritative sources: [AWS Reliability Pillar](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html), [PostgreSQL backup](https://www.postgresql.org/docs/current/backup.html), [PostgreSQL continuous archiving](https://www.postgresql.org/docs/current/continuous-archiving.html), [restic restore](https://restic.readthedocs.io/en/stable/050_restore.html)

### Compliance and Privacy

121. `GDPR data flow map generative AI SaaS`
122. `controller processor subprocessor agent platform`
123. `zero data retention technical verification LLM provider`
124. `data residency enforcement model provider routing`
125. `right to deletion prompts traces embeddings backups`
126. `DSAR search across logs vectors and agent history`
127. `sensitive data detection before model API`
128. `AI vendor DPA security assessment checklist`
129. `NIST privacy framework agentic system`
130. `SLSA provenance AI agent deployment supply chain`

Authoritative sources: [EU GDPR text](https://eur-lex.europa.eu/eli/reg/2016/679/oj), [NIST Privacy Framework](https://www.nist.gov/privacy-framework), [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data), [NIST SSDF](https://csrc.nist.gov/Projects/ssdf), [SLSA](https://slsa.dev/spec/v1.1/)

### Developer Experience

131. `agent platform OpenAPI public API design`
132. `idempotency key SDK agent run creation`
133. `local agent tool sandbox emulator`
134. `JSON Schema tool contract compatibility testing`
135. `agent trace replay developer debugging`
136. `API error taxonomy retryable versus terminal`
137. `semantic versioning connector and tool contracts`
138. `golden path internal developer portal agent service`
139. `synthetic provider fixtures deterministic agent tests`
140. `twelve factor configuration agent workers`

Authoritative sources: [OpenAPI](https://spec.openapis.org/oas/latest.html), [JSON Schema 2020-12](https://json-schema.org/draft/2020-12), [Backstage](https://backstage.io/docs/), [Semantic Versioning](https://semver.org/), [Twelve-Factor App](https://12factor.net/)

### Minecraft-Specific Platform Operations

141. `multi tenant Minecraft server fleet control plane architecture`
142. `Pterodactyl egg version catalog reconciliation`
143. `modpack artifact provenance hash scanning pipeline`
144. `Forge NeoForge Fabric Quilt compatibility matrix service`
145. `Minecraft node placement noisy neighbor CPU tick latency`
146. `canary modpack rollout automated join save restore tests`
147. `per tenant Minecraft backup export and portability`
148. `Minecraft server desired state drift reconciliation`
149. `Minecraft EULA monetization SaaS hosting responsibilities`
150. `player data deletion export multi tenant Minecraft platform`

Authoritative sources: [Minecraft EULA](https://www.minecraft.net/en-us/eula), [Pterodactyl egg creation](https://pterodactyl.io/community/config/eggs/creating_a_custom_egg.html), [Wings configuration](https://pterodactyl.io/wings/1.0/configuration.html), [Forge](https://files.minecraftforge.net/net/minecraftforge/forge/), [NeoForge server guide](https://docs.neoforged.net/user/docs/server), [Fabric server guide](https://fabricmc.net/use/server/), [Quilt server guide](https://quiltmc.org/en/install/server/), [Modrinth API](https://docs.modrinth.com/api/), [CurseForge API](https://docs.curseforge.com/), [spark](https://spark.lucko.me/docs/)

## Prioritized Top-25 research backlog

1. **Define and mechanically enforce tenant context.** Every API, job, tool call, cache key, object, trace, and billable event depends on trustworthy tenant identity.
2. **Threat-model tool execution and choose an isolation boundary.** Agents may execute code or network requests; container defaults alone may not meet the risk.
3. **Build cross-tenant isolation tests for every storage plane.** Database RLS does not cover vectors, caches, files, queues, logs, or backups.
4. **Create an action-risk classification and approval policy.** Read operations, reversible writes, external messages, billing changes, and destructive actions need different authority.
5. **Specify durable run semantics.** Retries, cancellation, replay, timeouts, and partial side effects must be deterministic enough to operate safely.
6. **Design tenant-scoped secrets and delegated OAuth.** Long-lived shared credentials would undermine both isolation and auditability.
7. **Establish a tamper-evident action and approval ledger.** Operators need to reconstruct who requested, approved, changed, and executed each action.
8. **Define the model-provider routing contract.** Capabilities, residency, fallback, structured outputs, rate limits, and allowed providers must be policy-driven.
9. **Test prompt injection and untrusted-content boundaries.** Minecraft logs, mod metadata, tickets, websites, and connector data can all become hostile model input.
10. **Design an idempotent usage ledger.** Billing needs exact attribution and reconciliation even when events are retried, delayed, or reordered.
11. **Define platform SLIs, SLOs, and error budgets.** Process uptime alone does not measure agent completion, action correctness, or Minecraft availability.
12. **Implement end-to-end trace correlation with redaction.** Diagnosis needs continuity across models, tools, queues, integrations, and nodes without leaking tenant data.
13. **Produce a complete data inventory and lifecycle map.** Retention, deletion, residency, DSAR, and zero-retention claims depend on knowing every data copy.
14. **Research provider data-control guarantees by account and endpoint.** “Zero retention” must be tied to documented provider behavior and contract scope.
15. **Design regional and provider failure modes.** The platform should specify what queues, pauses, fails over, or requires approval during outages.
16. **Prove tenant-scoped restore capability.** A SaaS platform must restore one customer without reverting or exposing another.
17. **Secure integration onboarding and webhook processing.** OAuth scopes, signatures, replay defense, revocation, and sync recovery are common compromise points.
18. **Define spending, concurrency, and abuse limits.** Agents can create denial-of-wallet incidents even without a traditional security exploit.
19. **Establish evaluation gates for model or prompt changes.** Provider fallback is unsafe unless behavior and tool-use compatibility are measured.
20. **Create signed artifact provenance for mods, loaders, eggs, and images.** Minecraft platform automation executes a large third-party supply chain.
21. **Design a Minecraft desired-state reconciler.** The platform needs to detect and resolve drift among catalog, egg, filesystem, container, loader, and modpack state.
22. **Build staged Minecraft rollout and rollback procedures.** Canary nodes and automated join/save/restart/restore tests reduce fleet-wide failures.
23. **Research node placement and noisy-neighbor controls.** Minecraft’s main-thread behavior makes generic CPU quota accounting inadequate.
24. **Define customer portability and ownership.** Public ownership claims should map to exportable code, configs, credentials, histories, worlds, and backups.
25. **Publish platform security, privacy, and operational documentation.** Public documentation should expose the evidence customers need for technical due diligence.

## Recommendation Status

The gaps, queries, and backlog above are research recommendations and open questions. The linked standards and documentation establish relevant concepts and source material; they do not establish that Tectonic Agents currently implements them, that public claims have been verified, or that any design is accepted for deployment.
