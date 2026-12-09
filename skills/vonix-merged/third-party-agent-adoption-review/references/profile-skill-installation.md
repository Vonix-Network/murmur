# Installing a portable skill set into a Hermes profile

Use after an adoption review returns `ADOPT` or `ADOPT_WITH_GATES` for one or more portable
skills, and the owner has authorized the install. This is the port procedure: it produces skills
that load, resolve their own references, and survive the scratch tree being pruned.

## Port, do not run the vendor installer

A vendor install command (`npx skills add <repo> --skill <name>`, a plugin marketplace, a
`./install.sh`) installs whatever that installer decides, writes into directories you did not
choose, and usually brings the whole package. Port the cited skills by hand into the profile:

```bash
# review clone stays in the disposable scratch tree; only the copy is durable
S=~/.hermes/profiles/<profile>/skills
cp -a <review>/<repo>/skills/<name> $S/<category>/<name>
```

Port by hand when any of these hold:

- the package is large and you want a subset (a 65-skill repo where four are cited);
- the installer targets `~/.claude/skills`, `~/.agents/skills`, or a project `.hermes/` instead of
the profile root you want;
- the package ships tests, evals, or a corpus that is not read at runtime;
- cross-skill relative links must be rewritten before the skill is self-contained.

Run the vendor installer only when it is the sole supported path AND it is confined to the
profile you named. Read its script first: an installer that downloads a binary or pulls unpinned
packages is an effect, not a copy.

## Inventory what the skill actually reads

Before copying anything, find the runtime reads. Copying the whole repo hides which files matter
and which are dead weight:

```bash
# JS/TS runtime reads
search_files(pattern="require\\(|from ['\"]|readFileSync", path="<skill dir>")
# cross-skill links that will break when the sibling is not copied
grep -rn '\.\./[a-z0-9-]*/' <skill dir>/SKILL.md
```

A `../<sibling>/references/x.md` link means the skill is not self-contained. Either copy the
sibling (and accept the larger surface) or extract the one cited section into the skill's own
`references/`. Extract when the sibling brings a whole orchestration framework to support one
link; copy when the skill's workflow genuinely spans several siblings.

**Done when:** every path the skill reads at runtime is inside the skill directory or a copied
sibling, and every `../` link either resolves or has been rewritten.

## Rewrite absolute and project-relative paths

A skill authored for a project-local install hardcodes that layout. At profile level it resolves
to nothing, and the failure is silent: the body looks fine and the command 404s.

```bash
grep -rn '\.hermes/skills/<name>' <skill dir> | wc -l     # count before trusting the copy
```

Replace every occurrence with a placeholder that the body then defines once:

```bash
<name>-skill-dir/scripts/<launcher>    # placeholder
# and in the body, one explicit sentence:
#   In this install <name>-skill-dir resolves to <absolute profile path>.
```

Never leave a path that only resolves under a project checkout. If the body already has a
`<skill-base-dir>` concept, extend its explanation rather than adding a second convention.

**Generated artifacts carry the same bug.** A persona/briefing generator run inside the review
clone emits the clone's absolute path into its output. That path dies when the disposable tree is
pruned. Regenerate against the installed root, or strip the path preamble and state the scope in
the skill body instead. Check with:

```bash
grep -rn 'cache/scratch\|/tmp/' <skill dir> | wc -l    # must be 0 before you call it done
```

## Resolve what the body reads, not just what it links

A markdown link is the obvious dependency; a backticked command is the one that bites. The body
says `node scripts/normalize-quotes.js <file>` or `--config examples/<name>.json` with no link to
grep for, the subset copy omitted `scripts/` or `examples/`, and the failure surfaces only when a
future session runs the skill for real:

```bash
# every directory the body reads from, regardless of link syntax
grep -oE '(scripts|references|examples|templates|assets)/[A-Za-z0-9_./-]+' <skill dir>/SKILL.md | sort -u
```

Copy the helpers the body names, then re-run the body's own command once from a foreign cwd.

**Do not chase the vendored repo's doc graph.** Copying a `PROOF.md` or a corpus `README.md`
because one link pointed at it pulls in the next link, and the next: a two-file copy became a
nineteen-file closure, then a broken contributor link, then a generator schema. Ship what the skill
reads at runtime and rewrite the rest to the upstream URL with a clause saying it is not shipped.
The installed tree is an operating artifact, not a mirror.

## Run the skill's own self-check before trusting the install

A ported skill carries a `## Verification` section, and it is frequently wrong about its own files:
a `--help` documented for a script that rejects every unknown word, a reference named in prose but
absent from the subset, a rule count copied from a README that no longer matches the engine. Run
each claimed command. When one cannot pass, decide which side is wrong — fix the claim so the next
session is not misled, or fix the install so the claim holds — and report which you did. A green
install with a false self-check hands the next session a fail-open gate.

Cross-check any number the ported doc asserts (rule counts, skill counts, allowance thresholds)
against the installed artifact. A count that came from an upstream README is a claim, not a fact.

## Frontmatter edits can silently unlist a skill

Rewriting a `description:` is the most damaging small edit available: a plain (unquoted) YAML scalar
containing `: ` is invalid, the file still looks correct, no command errors, and the skill simply
disappears from `hermes skills list`. Quote the value as soon as it contains a colon, a leading
`*`/`&`/`#`, or a quote character:

```yaml
description: "Use before X. Covers a, b, c: the concrete tells it removes."
```

After any frontmatter edit, confirm the name still appears (`hermes skills list | grep <name>`). A
verbose, trigger-rich description is worth quoting over — good descriptions decide whether a future
session loads the skill at all, so add the concrete trigger words rather than trimming the text.

## Directory rules that decide whether it loads

- A helper script needs a sibling `SKILL.md` in an ancestor directory. A bare
  `<category>/<thing>/scripts/gate.py` with no `SKILL.md` is invisible to the catalog and to
  `hermes skills list`; move it under the skill that documents it.
- The category directory (`design/`, `games/`, `writing/`) is cosmetic grouping. Rename freely;
  the skill's `name:` frontmatter is the identity.
- Strip test files from the copied payload (`*.test.js`) unless the skill instructs running them.
- Keep the licence file inside the skill directory. When the skill carries sentences from another
  project, keep its `CREDITS.md`/`NOTICE` too: the notice is the grant, and deleting it during a
  cleanup pass silently breaks the licence.

## Verify the install, not the copy

1. `hermes skills list` and confirm each new name appears as `local` and `enabled`. A skill that
   copied cleanly and does not list is not installed.
2. Run the skill's own first-stage command from a foreign cwd so a cwd-dependent path bug surfaces
   (`cd /` before the call).
3. Grep for the two failure shapes above: leftover `.hermes/skills/<name>` and leftover
   scratch/tmp paths. Both counts must be 0.
4. For anything with a binary engine, verify the shipped digest against the manifest the package
   carries, and turn telemetry off before first use if the package offers it.
5. Sweep the whole root mechanically rather than hand-typing each check. The four shapes are: an
   unquoted `description:` containing `: ` (silently unlists the skill), a dangling relative
   markdown link, a leaked `cache/scratch` or `/tmp/` path, and `__pycache__`/`.pyc` junk. A
   dependency-free checker ships with this skill:

```bash
python3 <adoption-skill-dir>/scripts/skill-install-verify.py --root <profile>/skills
```

   It reports each shape with its file and exits 1 on any finding. Exit 0 is clean. If it errors
   on an older Python, do the four checks by hand; they are one `grep` and one `os.walk` each.

**Done when:** every skill lists, every stage-0 command runs from `/`, and both path greps are 0.

## After the install settles

**A sibling session or the curator can be installing into the same profile.** Two lanes writing one
tree interleave, and a read-back taken mid-write describes a state that is already gone. Before the
first copy, check for a recent writer; if one is active, stop writing, verify what already landed,
and repair the gaps rather than recopying over it:

```bash
find <profile>/skills -newermt '-3 minutes' -type f | grep -v usage.json | head
grep -oE '\[[0-9]{8}_[0-9]{6}_[0-9a-f]{8}\]' <profile>/logs/agent.log | tail -5 | sort -u
```

A "modified by sibling subagent" warning from the editing tool is a real write, not noise: re-read
the file immediately before patching, and keep the sibling's changes instead of replaying yours.

The skill curator also runs in the background against the live profile. It may rewrite descriptions
and reorder sections. Do not treat a changed mtime as corruption, and do not treat an unchanged
body as proof nothing happened:

```bash
grep -c '<a stable marker sentence from the body>' <skill dir>/SKILL.md   # invariants intact?
```

Re-check the body invariants (the numbered rules, the gate commands, the licence pointer) after a
pause rather than re-reading the whole file for style.

## Rollback

The install is reversible because nothing outside the copied directories references it: remove
the skill directory and, if it was routable, its one line in the house router skill. Do not leave
an orphan pointer in a router or a `related_skills` list; a dangling skill name costs a lookup on
every future session that reads the router.
