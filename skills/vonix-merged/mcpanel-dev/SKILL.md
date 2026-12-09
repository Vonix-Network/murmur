---
name: mcpanel-dev
description: Develop mcpanel; use for control-plane/web routing, OIDC/SSO, tenant auth, MCP tools, and safe deployment verification.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/mcpanel-dev sha256:b80227e46efd3f43; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# mcpanel-dev router

Use for `vonix-ai-ops-web`/`vonix-ai-ops-control` mcpanel development, host routing, OIDC/SSO, session/auth boundaries, MCP tools, backend/frontend integration, or deployment diagnosis. Do not conflate it with Discord Panel, Venary admin, or Tecton.

## Contract

- Pin repo/service/domain, source/deployed identity, control-plane/web process, DB, and current route before editing.
- Auth/tenant/MCP boundaries fail closed: derive identity from verified session, scope tools/hosts, reject malformed URLs/userinfo/SSRF, and never expose tokens/private data.
- Trace producer → route → consumer → runtime activation. Source code, service-active, or a passing unit test is not user-path proof.
- Preserve owner changes, back up before broad edits, use staged/reversible changes, and read back actual health/endpoint/tool behavior.
- Deployment, credential, DNS, OAuth, messaging, or production changes require separate owner authority.

## Route

For SSO specifics load `references/sso-flow-triage.md`; otherwise use current repo instructions and the relevant Hermes/Vonix safety skill.
