# Using skills in the Agent Zero Web UI

Source: `docs/guides/skills.md` in `agent0ai/agent-zero`.

## Open the selector

1. Open a chat.
2. Click the `+` button in the chat input.
3. Click `Skills`.
4. Search the list and click a skill to add or remove it.

Active skills appear at the top of the selector and are added to the `Protocol` part of the prompt.

## Pinning rule

Pin a skill when the current chat must follow the same special procedure for multiple turns, such as creating an Agent Profile, reviewing a plugin, following a writing format, repeating a data-cleaning recipe, or maintaining a project checklist.

Do not pin a skill merely because it might be useful later. Keep the active list short so the agent has less irrelevant protocol context.

## Control boundaries

| Control | Changes |
| --- | --- |
| Skills | Adds a focused procedure to the current prompt protocol |
| Agent Profiles | Changes broader role and behavior |
| Projects | Adds workspace, files, memory, secrets, and project instructions |

An Agent Editor profile-wide Skills visibility policy controls discovery and new loading; it does not erase skill text already stored in chat history.

## Cleanup

If Agent Zero follows an old procedure, open the Skills selector and remove active skills that do not belong in the chat.

## Developer boundary

This guide is for using skills in the Web UI. For writing or contributing a skill, load `references/contributing-skills.md`.

## Verification

After adding or removing a skill, inspect the active-skills list and confirm the current prompt protocol contains only the intended procedures.
