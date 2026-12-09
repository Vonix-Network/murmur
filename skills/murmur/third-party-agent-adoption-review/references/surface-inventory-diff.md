# Surface inventory diff — reference agents vs your own registry

Use when the owner asks for a complete agent ("everything you'd possibly want") built by synergising features from several reference agents, and you must
produce a defensible inventory of what is present, what is missing, and what
should be refused. The deliverable is a diff with a verdict per row, not a
feature list.

Two failure modes this prevents. An ungrouped diff reads as a wall of gaps and
starts a rebuild of capabilities that already exist under another name. A diff
taken from documentation instead of a registry produces numbers nobody can
reproduce.

## 1. Enumerate both sides from source, never from prose

Read the reference's registry literal and your own live registry. README counts
are curated and drift; a documented tool count is a claim about the docs.

```bash
# reference: the list constant, not the README
sed -n '11,56p' toolsets.py | grep -oE '"[a-z_0-9]+"' | tr -d '"' | sort -u | wc -l

# target: its own live registry, through its API
curl -sS --cacert <cert> "https://<host>:<port>/api/tools" -H "Authorization: Bearer $TOKEN" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); t=d if isinstance(d,list) else d['tools']; print(len(t))"
```

**Prefer the running service's registry over the source tree.** A name present
in source may be unregistered at runtime; a name in the running registry is
reachable. When they disagree, the runtime wins and the disagreement is itself a
finding.

## 2. Do not diff with `comm` and a loose grep

Two traps, both of which silently corrupt the result:

**Collation.** `comm` needs the same collation on both inputs. A `sort` in one
locale and a Python `sorted()` in another produce `comm: file 2 is not in sorted
order` and a nonsense diff that still prints rows. Sort both sides in one place:

```bash
LC_ALL=C sort -u a.txt > a.sorted && LC_ALL=C sort -u b.txt > b.sorted
comm -12 a.sorted b.sorted
```

**Stray keys.** Grepping a config/registry file for `"[a-z_]+"` catches object
keys and structural tokens alongside the tool names — `description`, `includes`,
`tools` all appeared as "missing tools" in one pass. Extract the list literal
specifically:

```python
import re
src = open('toolsets.py').read()
m = re.search(r'_HERMES_CORE_TOOLS\s*=\s*\[(.*?)\]', src, re.S)
names = sorted(set(re.findall(r'"([a-z0-9_]+)"', m.group(1))))
```

Sanity-check the extracted count against the file before using it: 51 names from
a 46-line list is plausible; 64 from the same list means structural tokens got in.

## 3. Classify every missing row — four groups, not one

A raw `missing` list is not a finding. Each name goes in exactly one group, and
the group decides the work:

| Group | Test | Verdict |
|---|---|---|
| **Nominal equivalent** | Capability exists under a different name (`search_files`→`search`, `delegate_task`→`delegate`, 14 `kanban_*`→one board store) | **Not a gap.** Do not add a duplicate tool. |
| **Real gap** | Genuinely absent capability | **Build**, one row per capability |
| **Consolidate** | The reference splits one capability across many tools (14 browser tools vs one that takes an `action` enum) | **Add actions to the existing tool.** Importing all N duplicates the schema cost on every turn. |
| **Cut** | Platform-specific to something the owner does not use, or out of product scope | **Refuse, with the reason recorded** |

Write the nominal rows down explicitly even though no work follows. Left out,
the next reader re-derives them as gaps.

**Consolidation is the highest-value judgment in the diff.** Check the existing
tool's action enum before declaring a gap: a single `browser` with
`action: read | screenshot` is present-but-partial, and the correct work is to
grow that enum, not to import fourteen sibling tools each paying schema cost on
every turn.

## 4. A name in code is not a registered capability

The inverse of built-but-unwired also exists and is easier to miss:

```bash
grep -rn '"web_search"' crates/*/src/      # hits — but is it a local tool?
```

A hit inside a provider passthrough (`sdk.rs` forwarding a *hosted* provider tool)
means the capability is delegated to the provider, not implemented locally. The
registry has no such name. Report it as **referenced-but-not-built**: anyone
reading that line would conclude the feature exists.

State which of the three it is, every time: implemented and registered ·
implemented and unregistered · referenced but not implemented.

## 5. Justify each best-of feature with source + reason, or cut it

For features drawn from other agents, every row needs the exact flag or
subcommand observed in the reference, and one sentence on why it earns a place
in *this* product. Read the reference's own `--help` rather than its website:

```bash
<ref-agent> --help | grep -E -- '--role|--plan|--advisor'
```

A web CLI reference can omit flags the binary supports. Cite the installed
binary's help or the repo's docs; note when a published reference page is
incomplete, because the next reviewer will reach for that page.

Rows that fail the test go in a **cut list with reasons**, not silently omitted.
The owner's bar is usually two-sided — everything wanted, nothing that should not
be there — and the cut list is the only artifact that proves the second half.
Reject on specific grounds: a flag the author's own help labels provider-flagged
abuse, an approval bypass that conflicts with the product's gate, TUI cosmetics
on a web surface.

## 6. State verified claims in greppable token form

When a claim is verified — by a reviewer or by you — write it in the exact token
the verifier would search for. Citing role *values* (`smol`/`slow`/`plan`) when
the check was for *flags* (`--smol`/`--slow`/`--plan`) makes the verification
unreproducible: the grep reports MISSING against a claim that is true. The row
must be auditable by the reader's own grep, or the verification did not happen.

## Report shape

```text
REFERENCE=<repo/version, ref or installed binary version>
TARGET=<live registry URL + count, and source tree ref>
HAVE=<count + names>
MISSING=<count, split into nominal / real / consolidate / cut>
TARGET_ONLY=<count + names>
BEST_OF=<per row: feature, source flag/command, why it earns a place>
CUT=<per row: feature, where seen, reason refused>
EFFECTS=NOT_PERFORMED
```
