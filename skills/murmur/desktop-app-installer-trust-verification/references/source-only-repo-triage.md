# Source-only repo triage

For a repo with source and **zero releases**: no artifact, no signature, no
reproducibility gate, no package manifest. The questions become: what runs at build
time, what binary ever entered history, and what does the code do.

Run in this order; each is cheap and each can end the review.

## 1. Confirm there is nothing to download

```bash
gh api repos/OWNER/REPO --jq '{created:.created_at,pushed:.pushed_at,stars:.stargazers_count,forks:.forks_count,issues:.open_issues_count,size_kb:.size,lic:.license.spdx_id}'
gh api repos/OWNER/REPO/releases --jq 'length'    # 0 = source only
gh api repos/OWNER/REPO/tags --jq 'length'        # 0 = no pinned version either
gh api "repos/OWNER/REPO/contributors?per_page=100" --jq 'length'
gh api users/OWNER --jq '{login,created_at,public_repos,followers}'
```

Use authenticated `gh`, never `curl`: a private repo returns 404 and reads as missing.
An account years old with a normal repo count and a 4-day-old repo is a maintainer who
rushed, not a throwaway.

## 2. Pin and inventory the tree

```bash
rm -rf review && git clone --quiet URL review && cd review
git fetch --quiet --unshallow 2>/dev/null || git fetch --quiet --depth 400 origin HEAD
git rev-parse HEAD
git status --short --branch              # clean tree or say it is dirty
find . -path ./.git -prune -o -type f -print | wc -l

# root commit — the strongest authorship signal
first=$(git rev-list --max-parents=0 HEAD)
git show --stat --format='%ci %s' "$first" | tail -3
git log --format='%ci' | cut -d' ' -f1 | sort | uniq -c      # commits per day
git log --format='%an <%ae>' | sort | uniq -c | sort -rn | head
```

A root commit of tens of thousands of lines with 500 commits in four days and dozens
of contributors is unaudited generated code. Say so as a *review-trail* caveat; do not
call it malicious.

## 3. Nothing executes at build time

```bash
find . -name build.rs -not -path './.git/*'          # expect none
grep -n 'urllib\|requests\|urlopen\|Invoke-WebRequest\|curl' scripts/*.py scripts/*.ps1
```

A `build.rs` inside a **dependency** that compiles vendored C through `cc` is normal.
Open it and name what it builds — for `retour` this is `libudis86` decoding trampoline
lengths, which the design needs:

```bash
find ~/.cargo/registry/src -maxdepth 2 -name '<crate>-<ver>' -exec sh -c 'ls "$1"; head -40 "$1/build.rs"' _ {} \;
```

## 4. No binary ever entered history

```bash
git rev-list --objects --all \
  | git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)' \
  | awk '$1=="blob" && $2>1000000 {print $2, $3}'
git rev-list --objects --all | awk '{print $2}' | grep -iE '\.(exe|dll|sys|bin|zip|7z|rar|so|dylib)$'
```

A single large generated source blob is fine; say which. Any PE/archive extension is
the finding.

## 5. Dependencies

```bash
cargo fetch --locked                        # exit 0 = every checksum resolves
cargo audit --json                          # vulnerabilities.found must be false
```

For each unfamiliar lockfile entry, resolve it rather than fearing it:

```bash
# who pulls it in
python3 - <<'EOF'
import re
t=open('Cargo.lock').read()
for blk in re.split(r'\n\[\[package\]\]\n', t)[1:]:
    if 'NAME' in blk and 'name = "NAME"' not in blk: print(blk.strip()[:300])
EOF
curl -sS https://crates.io/api/v1/crates/NAME -H 'User-Agent: review' \
  | python3 -c "import json,sys;d=json.load(sys.stdin)['crate'];print(d['name'],d['max_version'],d['downloads'],d['repository'],d['description'])"
```

A crate nobody recognises with a well-known maintainer and 700M downloads is a
dependency of a dependency (`zmij` is `dtolnay`'s double-to-string inside
`serde_json`). Confirm, then move on.

## 6. Static malbehaviour sweep

```bash
# obfuscation: bidi/format control chars, base64 runs, embedded blobs
python3 - <<'EOF'
import os,unicodedata
for root,d,f in os.walk('.'):
    if '.git' in root: continue
    for n in f:
        if not n.endswith(('.rs','.py','.ps1','.go','.ts','.js','.toml')): continue
        p=os.path.join(root,n)
        t=open(p,encoding='utf-8',errors='replace').read()
        for i,ch in enumerate(t):
            if unicodedata.category(ch)=='Cf' and ch!='\ufeff':
                print(p,t[:i].count('\n')+1,hex(ord(ch)))
EOF
grep -rn 'include_bytes!' --include=*.rs .
grep -rnE '[A-Za-z0-9+/]{200,}={0,2}' --include=*.rs .

# egress / persistence / elevation / credential access
grep -rniE 'reqwest|ureq|hyper|urlmon|URLDownloadToFile|telemetry|sentry|posthog|update.?check' --include=*.rs .
grep -rniE 'CreateServiceW|schtasks|CurrentVersion\\\\Run|Startup\\' --include=*.rs .
grep -rniE 'requireAdministrator|SeDebugPrivilege|AdjustTokenPrivileges|SetWindowsHookEx' --include=*.rs .
grep -rniE 'Login Data|Local State|dpapi|CryptUnprotect|lsass|GetAsyncKeyState|BitBlt|PrintWindow' --include=*.rs .
grep -rniE 'USERPROFILE|Documents|Desktop|Downloads|Chrome|Firefox' --include=*.rs . | grep -viE 'LOCALAPPDATA|test|//'
```

**Read every hit in context before reporting.** Ranked false positives seen in
practice: a `RegSetValueExW` that is a *test asserting* the import falls through to
Windows' own dll; `XSystemGetAnalyticsInfo` as a *stubbed console API the game calls*;
`XStoreDownloadPackageUpdatesAsync` as a *stub-table entry*, not a downloader. A widget
that refuses a path is protective; a regex matching `.ssh` in a deny-list is not theft.

For a Rust project carrying `retour`, note inline detours as an expected blast-radius
caveat (`hooks.rs` + the modules that register hooks), not as a finding, unless a hook
targets something the app has no business touching.

## 7. Safety switches and containment claims

```bash
# polarity of the switch, and whether the docs even name it
grep -rn 'XCL_NETWORK\|is_offline\|enabled()' --include=*.rs .
grep -n 'XCL_NETWORK' README.md          # absent = the user never learns it exists

# containment: which path classes bypass the jail
grep -n 'enum Target\|classify\|Translated\|GetFullPathNameW' src/vfs*.rs
```

Two failures worth hunting by shape:

- **opt-out privacy switch** — `enabled()` returns true only when the var equals one
  literal, so the lockdown is OFF by default. Read the comparison, then check the
  tracker: a project often has an open PR adding the warning that the docs lack.
- **partial containment** — the resolver jails the game-folder class into an overlay,
  then hands a *translated mount* to `GetFullPathNameW` (which resolves `..` lexically)
  and calls the original API on the result with no second check. `..` therefore escapes
the data folder. Confirm no test covers `..`; absence of the test is the evidence that
  the branch was never considered.

## 8. Answering "find me a proper <tool> instead"

Enumerate by class and name what you vetted, with the official route:

```bash
gh release view --repo OWNER/REPO --json tagName,publishedAt,assets --jq '{tag:.tagName,published:.publishedAt,assets:[.assets[]|{name,size}]}'
```

Rules for the answer:

- If nothing legitimate exists for the class, **say so as the state of the field**, and
  name the official vendor routes instead. An owner told "keep looking" keeps looking
  and lands on a fake download.
- Point at the project's own site and its own impersonation warning where it has one,
  and give the exact current tag and asset sizes you verified.
- Separate "runs X games on the console" from "runs X games on a PC" — a homebrew
  build for console developer mode is not a PC emulator, and owners conflate them.
- A source-only project's operational rule belongs in the answer verbatim: clone and
  build it yourself, because anything offered as a prebuilt installer is third party
  and unreviewed.
