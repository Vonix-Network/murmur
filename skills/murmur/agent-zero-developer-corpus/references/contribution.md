# Contributing to Agent Zero

Source: `docs/guides/contribution.md` in `agent0ai/agent-zero`.

## Before coding

- Use `docs/setup/dev-setup.md` for the local development environment.
- Use `docs/guides/create-plugin.md` before building a new plugin.
- Use DeepWiki for architecture and source-linked internals.
- Search open and recently closed upstream PRs for overlapping work.

## Standard workflow

1. Fork the Agent Zero repository.
2. Clone the fork locally.
3. Add an `upstream` remote pointing to `agent0ai/agent-zero`.
4. Sync from the current upstream target branch.
5. Create one focused branch with a descriptive name.
6. Make the smallest change that satisfies the requirement.
7. Follow the existing code style; the guide says Agent Zero generally follows PEP 8.
8. Update Markdown documentation when user-facing behavior changes.
9. Run and record relevant tests.
10. Push the branch to the fork.
11. Open the PR against the current appropriate upstream branch.
12. Include purpose, scope, context, and test results.
13. Keep the source branch alive until merge or intentional closure.
14. Address reviewer feedback without widening scope silently.

Do not assume `development` is always the target branch; use current comparable upstream contributions or maintainer guidance.

## Publication path

- Core bugfixes and built-in docs: clean fork/clone and upstream PR.
- Community plugin: own public repository, then current `agent0ai/a0-plugins` index process.
- Skill: develop in `usr/skills/`, move stable contributions to `skills/`, or publish a dedicated collection.
- Private experiments, credentials, local R&D, and customer assets: private workspace or repository.

## Documentation stack

- Local repository docs: practical setup, screenshots, and user workflows.
- DeepWiki: architecture and deep internals.
- Current source: exact behavior and contracts.
- GitHub Flavored Markdown: tables, task lists, callouts, and fenced code blocks when useful.

## Review evidence

A PR is not complete because it exists. Report the exact branch, base target, changed paths, tests, runtime observations, source revision, unresolved concerns, and whether any publication or owner-authority gate remains.
