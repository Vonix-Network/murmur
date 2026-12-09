# Licence and provenance chain audit

Run this when the candidate is a **fork, a rewrite, or a vendored copy** and the
question is whether the tree can legally be built on and redistributed. It answers
a different question from the malware sweep and from the parity audit, and it is
the one where "the repo says MIT" is least likely to be true of the whole tree.

A fork can be honestly MIT for its own contributions and still ship files it has no
right to license. Treat the repo-level badge as a claim about the *badge*, not the tree.

## Procedure

### 1. Establish each link's actual licence text, at a ref you name

`gh api repos/<o>/<r> --jq .license.spdx_id` is a metadata field the owner controls,
and it reports `NOASSERTION` when GitHub cannot detect a recognised licence file —
which is itself a finding, not a gap to work around. Read the text.

```bash
gh api "repos/<owner>/<repo>" --jq '{license:.license.spdx_id, fork:.fork, parent:.parent.full_name}'
for f in LICENSE LICENSE.md LICENSE.txt; do
  curl -s -o /tmp/_lic -w "$f %{http_code}\n" "https://raw.githubusercontent.com/<owner>/<repo>/<ref>/$f" \
    && head -3 /tmp/_lic && break
done
```

Note `fork: false, parent: null` when it appears: a repo described as a fork but not
created as a GitHub fork has **no ancestry to inherit** — no automatic provenance, no
merge base, and a hand-written `NOTICE` as the only record of where the code came from.

### 2. Read what the fork's own licence says about upstream material

A licence headed **"MIT (Fork Contributions Only)"** or carrying a scope paragraph is
telling you it does not cover the whole tree. Read the scope sentence verbatim and
quote it in the report. Typical shapes:

- "This license applies only to contributions authored in this fork after divergence"
  → every pre-divergence file is out of scope, and its terms are whatever the upstream
    repo's are, which you must then establish separately.
- "does not relicense, replace, or supersede rights associated with upstream-authored
  code" → the fork has explicitly declined to grant you rights it lacks.

This is the sentence that decides the disposition. A fork whose licence disclaims
licensing of upstream material cannot be made clean by adding a `NOTICE`; the missing
thing is a grant, and a notice is not a grant.

### 3. Prove whether upstream-originated material is actually present

Do not infer it from the project's description. Measure it: take the upstream repo at a
ref contemporary with the fork's divergence, and diff a sample of the files a fork is
most likely to have copied — skills, docs, prompt text, config templates, any
catalogue-like corpus. These are the files people vendor wholesale.

```bash
# pick an upstream ref near the fork's creation date
gh api "repos/<upstream>/commits?until=<fork-created-date>&per_page=1" --jq '.[0].sha'

same=0; diff=0; miss=0; n=0
for f in $(find skills optional-skills -name 'SKILL.md' | head -40); do
  n=$((n+1))
  code=$(curl -s -o /tmp/_a -w '%{http_code}' \
    "https://raw.githubusercontent.com/<upstream>/$REF/$f")
  if [ "$code" = 200 ]; then
    if diff -q /tmp/_a "$f" >/dev/null 2>&1; then same=$((same+1)); else diff=$((diff+1)); fi
  else miss=$((miss+1)); fi
done
echo "sampled=$n identical=$same modified=$diff not_in_upstream=$miss"
```

Read the three numbers together, and say what each means:

| Result | Meaning |
|---|---|
| byte-identical | Copied verbatim. Upstream authorship, upstream terms, no dispute. |
| present-but-modified | Derived work. Upstream authorship survives the edit; the file still needs the upstream grant. |
| not in upstream | Genuinely the fork's own, or from a third source you have not identified |

A single byte-identical file is enough to prove the chain is not closed. Report the
sha256 of both sides so the reviewer can confirm without repeating the sample.

**A diff loop that cannot tell "differs" from "errored" will invent findings.** In the
loop above, a path prefix that does not resolve makes `diff` exit non-zero with a
"No such file" on stderr, and an `if diff -q …; then same else diff` branch counts that
as *content difference*. One pass reported five licence files as differing when the
right-hand side was simply the wrong path (repo root vs the `skills/` subdirectory);
they were byte-identical. Guard both operands before reading any difference:

```bash
test -s "$a" && test -s "$b" || { echo "UNRESOLVED: $a $b"; continue; }
cmp -s "$a" "$b" && echo IDENTICAL || echo DIFFERS
```

Re-verify a surprising result by hash on both sides (`sha256sum "$a" "$b"`) — equal
digests next to a reported difference means the comparison was broken, not the corpus.
Report the correction as plainly as the finding; a diff loop you trust is the only reason
the rest of this audit means anything.

### 4. Check the notice obligation at the level the licence actually sets

MIT's operative condition is that the copyright and permission notice are included in
all copies. So the test is a grep for the upstream holder's notice, over the whole tree
including extension-less files:

```bash
grep -rn "Copyright (c) <year> <Holder>" . 2>/dev/null | grep -v node_modules | head
grep -rn "Permission is hereby granted" --include='*' . | grep -v node_modules | head
```

Zero hits for the upstream holder, alongside byte-identical upstream files, is a
concrete unmet condition — state it that way rather than as a risk.

**Do not confuse the notice with the licence text.** A `NOTICE` or
`UPSTREAM_ATTRIBUTION.md` that credits authors is attribution metadata; it does not
supply the permission grant, and several licenses require the *grant* to travel. Check
whether those files claim to grant anything: a well-formed one says it is "attribution
metadata only and does not grant new rights", which is correct and also means it is not
the fix.

### 5. Watch for a stale premise about the upstream link

A repo that genuinely published no root licence at one point may publish one later.
Before reporting "upstream is unlicensed", check the licence file's own history:

```bash
gh api "repos/<owner>/<repo>/commits?path=LICENSE&per_page=5" \
  --jq '.[] | "\(.commit.author.date)  \(.sha[0:8])  \(.commit.message|split("\n")[0])"'
```

A `LICENSE` whose only commit is a docs commit months after repo creation means the
premise "no root LICENSE" was true when recorded and is now stale. Correct it in the
report explicitly — an earlier note of yours being wrong is a finding, and leaving it
standing sends the next reviewer to the wrong file.

### 6. Decide whether the corpus is redistributed at all — the clearing test

When the encumbered material is a *corpus the product reads* rather than code it
compiles or ships, the obligation may not be triggered at all. Attribution duties attach
to **distribution**, so establish whether the files are part of any distributed artifact
before escalating: a finding that costs the owner a decision nobody needed is as much a
defect as a missed one.

```bash
git ls-files | grep -c 'SKILL.md'        # 0 => nothing tracked in the repo
git ls-files | grep -E '^(skills|optional-skills)/'   # no tracked corpus tree
cat .gitmodules 2>/dev/null            # no submodule carrying it either
cd <corpus-dir> && git rev-parse --show-toplevel 2>/dev/null   # "not a git repo" => runtime dir
sudo tr '\0' '\n' < /proc/$(systemctl show <unit> -p MainPID --value)/environ \
  | grep -i '<ROOT_ENV>'               # proves it is read from the host at runtime
```

Zero tracked files **plus** a configured runtime root is a clean result: the product
*uses* the corpus, it does not *distribute* it, so no attribution obligation fires and no
owner risk acceptance is required. Say that explicitly, and record the escape condition
rather than a vague reassurance — the finding returns the moment the corpus enters a
distributed artifact:

> Escalates if and only if (i) the corpus becomes part of a distributed artifact **and**
> (ii) any file in it is upstream-origin and not permissively licensed.

Then measure (ii) so the condition is decided rather than deferred:

| Per-skill check | Meaning |
|---|---|
| Root upstream licence covers its bundled corpus, no `NOTICE` narrowing it | Every file inherits it; permissive use needs only the notice to travel |
| A per-skill `LICENSE` file inside the skill directory | That file's terms govern that skill; check it byte-identical to upstream's copy |
| A third-party skill upstream itself vendors (a named individual's copyright) | Upstream's attribution is the correct one to carry; it is not an upstream-origin defect |

Per-skill licences travel with the file, so a permissive one that is intact in your copy
satisfies the obligation **for that skill** without any repo-level work. Distinguish
"upstream-origin, permissively covered" from "unlicensed text": only the second is the
defect shape, and conflating them escalates a non-problem.

### 7. A provenance document is a claim, not a record

Attribution files are written to justify decisions, so they overclaim in the direction
their author needed. Anything a `NOTICE` cites as the reason a boundary is cheap or a
risk is absent is a testable statement — verify the implementation exists:

```bash
grep -rn '<ProtocolOrCapabilityName>' --include='*.rs' crates | grep -v test
```

Zero production hits behind a sentence like *"it speaks <protocol>, which costs nothing"*
means the stated justification for the surrounding decision was never built. This is not
a licence breach by itself, and the boundary may hold on other grounds — report it as an
**inaccurate statement in the provenance record**, which is a diligence defect the owner
may care about, and offer the two honest fixes: implement it, or correct the sentence.
Do not quietly rely on the claim, and do not delete the paragraph to make it true.

## Dispositions

| Finding | Disposition |
|---|---|
| Chain closes: upstream grant present, notice intact, no unlicensed vendoring | `ADOPT` on licence grounds |
| Encumbered corpus is runtime-only, never distributed, and permissively licensed | **Cleared — no owner decision.** Record the two-condition escape test |
| Fork is clean for its own code; a separable vendored corpus is encumbered | Take neither, or take the code and exclude the corpus — recorded as a scope decision |
| Fork's licence disclaims upstream material and upstream files are present without the upstream notice | **Blocked.** Not fixable by notice; requires the owner to accept the risk or drop the base |

## The escape hatch worth naming to the owner

The cheapest clean answer is usually **not** to repair the fork's chain. If the
encumbered material is a *separable corpus* (a skills catalogue, a docs tree, sample
assets) and the code you actually want is clean, then taking none of the corpus and
treating the fork as a read-only reference removes the entire obligation. Offer that as
the default before offering a remedy, and make clear which option requires the owner's
named risk acceptance:

- **exclude the corpus** — no new obligation, no owner decision needed;
- **redistribute it with the upstream licence text beside it** — permitted where the
  upstream licence is permissive, but it is the owner's risk acceptance, not the
  agent's, and it must be recorded as such.

Never write the second option up as "we fixed the licence with a NOTICE file".

## A licence finding is also a sizing finding

A candidate that is much larger than your own tree may be larger *only* in the
encumbered surface. Before treating size as a reason to prefer it, break the line count
and file count down by top-level tree and by vendored corpus. In one review the
apparent 110k-line advantage was almost entirely upstream product content — website
docs, platform plugins, a vendored skills catalogue, and placeholder tool stubs — none
of which was the runtime being compared. Measure the capability-bearing code separately
from the vendored content, or the licence liability reads as a feature advantage.
