# External API integration workflow

Source: `docs/guides/api-integration.md` in `agent0ai/agent-zero`.

## What the workflow provides

Agent Zero can analyze an official API example, execute it, remember a reusable pattern, and use global or project secrets. This is an integration workflow, not proof that arbitrary code or a provider is safe.

## Procedure

1. Start with an official provider example or its “Get Code” output.
2. Attach the code file or provide the snippet in a dedicated chat.
3. Ask Agent Zero to explain dependencies, parameters, response handling, and missing credentials before execution.
4. Store credentials in `Settings -> External Services` for broadly shared personal APIs, or Project Settings -> Secrets for project/client isolation.
5. Allow dependency installation and execution only within the intended workspace and authority boundary.
6. Save output in the project folder and read back the exact file path, size, and content type.
7. Record the working pattern in project instructions or curated memory only after it is verified.

## Credential boundary

The source example uses `GEMINI_API_KEY` as a placeholder credential name. Do not put a real value in prompts, source, public files, screenshots, or chat transcripts.

- Global secrets suit APIs used across projects.
- Project secrets isolate client- or project-specific credentials.
- Clear names such as `SERVICE_API_KEY` and `SERVICE_SECRET` help future maintenance.

## Memory maintenance

Memory may retain useful package names, credential names, working examples, and project preferences. It must be curated: remove stale provider patterns, wrong credential names, and outdated packages instead of trusting old memory.

## Best practices

- Use current official examples and provider documentation.
- Include error handling in reusable wrappers.
- Document available APIs in project instructions, including credential name and intended use.
- For frequent APIs, create a small reusable wrapper module with a clear function contract and tests.
- Keep generated files in the current project workspace rather than temporary paths.

## High-risk boundary

Payment, customer-data, production, account, or deployment APIs require separate owner authority, explicit data-class handling, and independent verification. “Agent Zero can execute the snippet” is not an authorization decision.

## Verification

Verify the exact request, response, produced artifact, credential scope, dependency set, and saved memory/instructions separately; a successful API call alone is insufficient.
