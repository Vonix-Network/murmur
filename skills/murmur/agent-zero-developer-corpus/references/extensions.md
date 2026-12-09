# Extension decision rules

Source: `docs/developer/extensions.md` in `agent0ai/agent-zero`.

## What an extension is for

Extensions are an advanced way to change Agent Zero behavior. Use one only when a normal plugin, project instruction, skill, or agent profile is insufficient.

Good candidates include:

- behavior at a specific lifecycle point;
- reusable prompt shaping;
- tight integration with core tools;
- preparing framework-owned state before a task starts.

## Prefer a simpler surface first

| Requirement | Prefer |
| --- | --- |
| Small user-facing feature | Plugin |
| Project-specific behavior or files | Project instructions |
| Specialized procedure | Skill |
| Broader role and behavior | Agent Profile |
| Lifecycle/core-tool/framework-owned integration | Extension |

Do not use an extension for a simple UI change, one-off script, or work that must be easy to remove. The official guidance says a plugin is usually cleaner in those cases.

## Investigation sequence

1. State the behavior that must change and why existing surfaces fail.
2. Load `references/plugins.md` and check whether a local plugin is sufficient.
3. If lifecycle or core behavior is involved, load the matching DeepWiki explanation.
4. Inspect the current source extension points before editing.
5. Keep the change small and easy to explain.
6. Add focused tests for the lifecycle behavior and a regression path.
7. Verify that disable/remove behavior is understood and observed.

## Maintenance rule

If a reader needs the full architecture to understand why an extension exists, link to the relevant DeepWiki page in the project documentation instead of copying a second architecture manual into the repository.

## Stop conditions

- Stop if the requirement is only a simple UI feature, one-off script, project instruction, skill, or profile.
- Stop if the required lifecycle hook is not confirmed in the current source.
- Stop before publication if the extension contains secrets, local-only paths, or unreviewed machine-specific behavior.
