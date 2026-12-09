---
name: zeon-skill-authoring
description: When creating or revising a Zeon skill.
author: Human operator, Zeon
category: (root)
---

<!-- provenance: hermes-default:zeon-skill-authoring sha256:df1dda44a9f707cd; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Zeon Skill Authoring

Write reusable instructions that Zeon can select from its skill index and follow without the original session. This skill covers authoring and checking skills; it does not cover runtime changes or tool implementation.

## When to Use

Use this skill when creating a skill or correcting an existing skill's trigger, procedure, prerequisites, or verification.

Create a skill only when a recurring task needs reusable knowledge or decisions beyond tool help, and no existing skill covers that need. Prefer improving an existing skill when its scope already fits.

Do not create a skill for a one-off answer, a session transcript, or instructions that merely repeat a tool's interface.

Every added skill competes for index space in every future turn's prompt. A marginal skill has an ongoing cost even when its body is never loaded. Add one only when its expected reuse justifies that cost.

## Prerequisites

Establish these before drafting:

- The recurring situation, intended outcome, and scope exclusions.
- The current index from `skills_list` and relevant bodies from `skill_view`.
- The destination directory and permission to write there.
- The tools, paths, services, dependencies, and access the procedure needs.
- The human author credit, followed by any agent credit.
- Command execution with Python 3 for the structural check below.

For this skill, the installation directory is `/home/vibegonex/.hermes/skills/zeon-skill-authoring/`. Establish the destination separately for other skills.

Use a draft file for checking before replacing the installed `SKILL.md`. Resolve missing prerequisites instead of assuming state from the current session.

## How to Run

1. Read the index and inspect the nearest matching skills.
2. Decide whether to create, revise, or skip a skill.
3. Draft the frontmatter and canonical sections using the procedure below.
4. Extract supporting material only where it earns its maintenance cost.
5. Run the checks in Verification and correct failures before saving.
6. Save the finished skill, then confirm its index entry and loaded body.

## Quick Reference

| Element | Rule |
| --- | --- |
| Description | Situation trigger, at most 60 characters, one sentence ending with a period. |
| Body | About 100 lines for a simple skill or 200 for a complex skill. |
| Headings | Use the exact canonical names in the specified order. |
| Helpers | Executable logic in `scripts/`; detailed material in `references/`. |
| Templates | Reusable output scaffolds in `templates/`. |
| Paths | Supporting paths are relative to the skill directory. |
| Credentials | Name environment variables; never include their values. |
| Voice | State reusable rules without dates or session narration. |

Line counts guide editing. They do not justify padding or omitting essential instructions.

## Procedure

1. **Define the reusable decision.**
   State what the skill enables that the agent cannot obtain from a tool call or existing skill.
   Identify a realistic request that should load it and a nearby request that should not.
   Stop authoring if the distinction adds no reusable value.

2. **Write the frontmatter.**
   Set `name`, `description`, and `author`.
   Credit the human first; use their supplied name when available.
   Keep the description on one line as a double-quoted string.
   Count its decoded characters, including spaces and punctuation.
   Do not repeat the skill name or add promotional wording.

   The description is a trigger, not a summary.
   Zeon sees the index each turn and loads a body only after selecting it.
   Describe the situation that warrants loading the instructions.

   For an illustrative skill named `archive-metadata-repair`:

   Bad description:
   ```yaml
   description: "Inspects report archives, extracts metadata, and generates detailed repair notes."
   ```

   This exceeds 60 characters and lists capabilities without a clear selection situation.

   Good description:
   ```yaml
   description: "When report archives fail metadata validation."
   ```

   This identifies the observed condition that should cause Zeon to load the body.

3. **Write the title and introduction.**
   Use `# <Skill> Name`, replacing the placeholder with the skill's title.
   Follow it with two or three sentences stating what the skill does and does not cover.
   Remove background that does not change execution.

4. **Write `## When to Use`.**
   Name the concrete triggers and relevant exclusions.
   Keep them consistent with the description.
   Avoid expanding a narrow trigger into an unrelated workflow.

5. **Write `## Prerequisites`.**
   Establish required tools, dependencies, paths, services, inputs, and access.
   Explain how to obtain or confirm any state the procedure depends on.
   Name credential environment variables without showing their contents.
   Do not assume that paths or services from the authoring session will exist later.

6. **Write `## How to Run`.**
   Give the shortest usable invocation or execution sequence.
   Identify required inputs and where outputs appear.
   Distinguish commands from tool calls, and use interfaces that actually exist.

7. **Write `## Quick Reference`.**
   List the few commands, arguments, paths, or decisions needed during execution.
   Keep detailed explanations in Procedure.
   Remove this section's duplication while retaining its canonical heading.

8. **Write `## Procedure`.**
   Order steps by their dependencies.
   State actions, decision rules, and expected intermediate results.
   Replace anecdotes with conditions and responses.
   For example, write “If the manifest is absent, generate it from the input directory.”
   Do not describe what happened during a previous attempt.

9. **Extract supporting material.**
   Put repeated parsing, transformations, validation, and CLI glue in `scripts/`.
   Use a script when deterministic code avoids repeated improvisation.
   Put long schemas, examples, and conditional background in `references/`.
   Put reusable document or configuration scaffolds in `templates/`.

   Keep selection rules and essential procedure in `SKILL.md`.
   State when to read each reference or run each helper.
   Resolve relative paths from the skill directory, regardless of the working directory.
   Create referenced files and test helpers before declaring the skill complete.
   Do not add empty directories or move unnecessary prose into a reference just to shorten the body.

10. **Write `## Pitfalls`.**
    List likely mistakes and the action that prevents or corrects each one.
    Use failures relevant to this workflow rather than generic cautions.

11. **Write `## Verification`.**
    Give the exact executable command or tool invocation, required inputs, and expected evidence.
    Name the exit status, output text, artifact contents, or state change that proves success.
    Include a relevant failure case when correctness depends on rejecting bad input.
    Ensure the prerequisites establish the command's dependencies.
    Never substitute “check it works” for observable evidence.

## Pitfalls

- A long capability summary makes index selection harder. Rewrite it around a specific situation and count its characters.
- A session narrative preserves incidental history. Convert it into reusable conditions and actions.
- Repeating tool help adds index cost without useful guidance. Use the tool directly or document the missing decision.
- Hidden paths, services, and access make instructions fail elsewhere. Establish them in Prerequisites.
- Renamed sections hide expected information. Use `## Verification`, not a decorated variant.
- Hundreds of unfiltered lines obscure the procedure. Delete repetition and extract material needed only in specific cases.
- A successful command alone may prove little. Name the output or state that establishes the intended result.
- Credential values can leak through examples and logs. Include variable names and redacted structure only.

## Verification

Before saving, set `candidate` to the absolute path of the draft `SKILL.md`.
Run this command with Python 3:

```bash
python3 - "$candidate" <<'PY'
import json
import pathlib
import re
import sys

text = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
assert text.startswith("---\n"), "Frontmatter must start the file"
parts = text.split("---\n", 2)
assert len(parts) == 3, "Frontmatter needs a closing delimiter"
front, body = parts[1], parts[2]
match = re.search(r"^description:\s*(.+)$", front, re.M)
assert match, "Missing description"
description = json.loads(match.group(1))
assert isinstance(description, str), "Description must be a string"
assert 0 < len(description) <= 60, "Description exceeds 60 characters"
assert "\n" not in description, "Description must be one line"
assert description.endswith("."), "Description must end with a period"
body = re.sub(r"(?ms)^```[^\n]*\n.*?^```[ \t]*$", "", body)
assert re.match(r"\s*# [^\n]+\n", body), "Missing skill title"
expected = [
    "When to Use", "Prerequisites", "How to Run", "Quick Reference",
    "Procedure", "Pitfalls", "Verification",
]
assert re.findall(r"^## (.+)$", body, re.M) == expected, \
    "Canonical sections must appear once, in order"
print("PASS: description length, punctuation, and canonical structure.")
PY
```

Passing evidence is exit status `0` and the exact printed `PASS` line.
This structural check does not establish semantic correctness.

Before saving, also inspect the complete draft and any supporting files:

- The description is one sentence, triggers on a situation, and does not repeat the name.
- Verification names an executable command or tool call and the exact evidence of success.
- No credential values appear in prose, code, examples, or captured output.
- No dates or narration of past attempts replace reusable rules.
- Every dependency is established and every referenced file exists.
- The human receives first author credit.
- The skill adds guidance beyond existing tools and skills.

Run the target workflow's verification when its prerequisites and authorized scope permit it.
Record untested behavior honestly; do not claim observed success from inspection alone.

After installation, call `skills_list` and confirm the intended name and description.
Call `skill_view` for that name and confirm the installed body matches the checked draft.