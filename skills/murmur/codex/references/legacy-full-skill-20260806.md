# Historical Codex reference — non-operational

This file is retained only for historical context. **Do not use its commands for current work.**

The authoritative Codex procedure is the parent skill:

```text
/root/.hermes/skills/autonomous-ai-agents/codex/SKILL.md
```

The current procedure requires:

- verify `codex --version` and `codex exec --help`;
- reproduce a working fresh `codex` session first;
- start non-interactive work with no `model_provider` override;
- read the actual startup banner for provider/model/sandbox/reasoning;
- use the current verified read-only command shape with `-o`, `--skip-git-repo-check`, and `--ephemeral`;
- place the JSON contract in the prompt;
- do not add `--output-schema` until a same-route probe proves it works;
- use Terra for independent review, with Sol limited to website security or explicit owner instruction;
- keep Hermes acceptance and owner effect authority separate.

Historical commands in this file are not validated against the current Codex CLI and must not be copied forward.
