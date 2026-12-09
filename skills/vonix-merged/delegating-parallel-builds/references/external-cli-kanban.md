# External CLI and Kanban lane

Use when the request names Claude Code, Codex CLI, Grok Build, OpenCode, or a durable Kanban workflow. First verify the installed Hermes version and live backend/capability; `delegate_task` is not a model selector and does not silently choose an external CLI.

Use headless/final-only CLI operation where supported, bound concurrency from live host resources and collision risk, and keep board lifecycle separate from the worker patch. Worker output remains candidate-only; parent integration and independent verification remain required.

Load the detailed design only when this branch matches: `references/external-cli-kanban-lane-design.md`, `references/worker-subprocess-bridge-pattern.md`, `references/worker-sidecar-service-slice.md`, and `references/file-backed-wave-status-tracker.md`.
