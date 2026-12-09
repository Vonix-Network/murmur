# Contributing Agent Zero skills

Source: `docs/developer/contributing-skills.md` in `agent0ai/agent-zero`.

## Mental model

| Artifact | Loading | Purpose | Format |
| --- | --- | --- | --- |
| Skill | Description/tag matching | Procedures and expertise | `SKILL.md` with YAML + Markdown |
| Tool | Always available in the prompt | Actions and functions | Python/code |
| Knowledge | Semantic recall | Facts and data | Text/documents |

The documented SKILL.md standard is intended to be portable across Agent Zero, Claude Code, Cursor, OpenAI Codex CLI, GitHub Copilot, and Goose.

## Official CLI

Invoke these through the `terminal` tool from the Agent Zero repository:

```text
python -m helpers.skills_cli create my-skill-name
python -m helpers.skills_cli list
python -m helpers.skills_cli validate my-skill-name
python -m helpers.skills_cli search "keyword"
```

Manual development creates a directory in `usr/skills/` with a `SKILL.md`; supporting `.py`, `.sh`, and `.js` files are optional.

## Required and common fields

The repository standard requires `name` and `description`. Common metadata includes:

- `version`;
- `author`;
- `license`;
- `tags`;
- `triggers`;
- `allowed_tools`;
- `metadata` such as complexity, category, and estimated time.

Use lowercase hyphenated names, a description that supports semantic matching, focused scope, numbered instructions, examples, troubleshooting, and related skills.

## Authoring workflow

1. Identify one expertise area and the phrases that should activate it.
2. Create the skill with the official CLI or manual `usr/skills/` structure.
3. Write frontmatter and an actionable body.
4. Add supporting scripts only when they reduce repeated manual work.
5. Validate with `python -m helpers.skills_cli validate my-skill-name`.
6. Start Agent Zero and test the skill on an ordinary matching task.
7. Follow the instructions manually and verify the result.
8. Increment the version when updating an existing skill.

## Quality rules

- Be specific and use checkable steps.
- Include examples and anticipated errors.
- Keep one skill focused on one expertise area; split unrelated scopes.
- Do not duplicate an existing skill.
- Include a license and respect licenses of included code.
- Keep secrets and private data out of public skill repositories.

## Contribution path

1. Fork `https://github.com/agent0ai/agent-zero` and create a focused branch.
2. Develop under `usr/skills/`.
3. Validate and test the skill.
4. Move a stable contribution to `skills/`.
5. Open an upstream PR with the purpose, scope, and test evidence.
6. For an independent collection, publish a repository containing `README.md`, `skills/`, and `LICENSE`.

The guide lists skillsmp.com and skills.sh as possible publication destinations; current platform rules must be checked before use.

## Discovery and lifecycle

- Skills are matched by name, description, and tags for the current query.
- They are not indexed into vector memory.
- Changes take effect after Agent Zero restarts.
- Skills do not directly call each other; the agent may combine them when appropriate.

## Verification

Validation is necessary but not sufficient: require CLI validation, a semantic activation test, a manual ordinary-path execution, and an independent review of the exact candidate before publication.
