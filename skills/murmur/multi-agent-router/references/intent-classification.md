<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Intent Classification

Analyze the user's request for these signals:

| Intent | Signals | Target Agent |
|--------|---------|-------------|
| **Code generation** | "write", "implement", "create a function", "add feature", code snippets, file paths | `auto-coder` |
| **Code review** | "review", "check this code", "what's wrong with", diff/PR references | `code-reviewer` |
| **Research** | "find out", "what is", "compare", "look up", factual questions | `web-researcher` |
| **Documentation** | "document", "write docs", "add docstrings", "README" | `doc-writer` |
| **Knowledge query** | "in our docs", "according to", references to internal documents | `knowledge-base` |
| **Git operations** | "merge", "rebase", "resolve conflict", "changelog", branch/commit references | `git-assistant` |
| **Messaging (Slack)** | "send to slack", "post in channel", slack channel names | `slack-connector` |
| **Messaging (Telegram)** | "send on telegram", "telegram bot", telegram-specific terms | `telegram-assistant` |
| **Security** | "scan for vulnerabilities", "check secrets", "security audit" | `security-scanner` |
| **CI/CD** | "pipeline", "build failed", "deploy", CI system names | `ci-helper` |

### Classification Rules

- **Use the strongest signal.** If the request mentions a specific tool, agent, or domain, route to that agent regardless of other signals.
- **Prefer explicit over implicit.** "Review this PR" goes to code-reviewer, even if the PR contains documentation changes.
- **Handle compound tasks.** If a request requires multiple agents (e.g., "write the feature and document it"), split into sequential sub-tasks and route each one.
- **Ask on ambiguity.** If the intent is genuinely unclear after analysis, present the top 2-3 options to the user with your reasoning and let them choose. Do not guess.
