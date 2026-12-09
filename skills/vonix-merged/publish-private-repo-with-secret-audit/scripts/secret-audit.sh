#!/usr/bin/env bash
# Secret audit for a committed repo. Reports FILENAMES and COUNTS only —
# never the matching content — so the transcript stays clean per AGENTS.md.
set -u
cd "${1:?repo path required}"

echo "=== entropy/high-bit-density matches by file (top 20) ==="
git grep -nIE '[A-Za-z0-9+/=]{40,}|[a-f0-9]{40,}|eyJ[A-Za-z0-9_=-]{20,}\.[A-Za-z0-9_=-]{20,}\.[A-Za-z0-9_=-]{20,}' \
  -- ':!package-lock.json' ':!*.lock' ':!*.svg' ':!*.png' ':!*.jpg' ':!*.jpeg' \
     ':!*.webp' ':!*.woff*' ':!*.ttf' ':!*.otf' ':!*.eot' ':!*.ico' ':!*.gif' \
     ':!dist/**' ':!public/vendor/**' 2>/dev/null \
  | cut -d: -f1 | sort | uniq -c | sort -rn | head -20

echo
echo "=== known-prefix scan (cloud / SaaS API keys) — filenames only ==="
git grep -lIE 'sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]+|AIza[0-9A-Za-z_-]{30,}|hf_[A-Za-z0-9]{20,}|nhk_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{20,}' \
  -- ':!dist/**' ':!*.lock' ':!package-lock.json' 2>/dev/null | head

echo
echo "=== explicit assignments to secret-y keys — filenames + counts only ==="
git grep -lInE '(password|passwd|secret|api[_-]?key|auth[_-]?token|access[_-]?token|private[_-]?key|client[_-]?secret)[[:space:]]*[:=][[:space:]]*[A-Za-z0-9_/+=-]{8,}' \
  -- ':!dist/**' ':!*.lock' ':!package-lock.json' ':!node_modules/**' 2>/dev/null | head -20

echo
echo "=== DB connection URIs — filenames only ==="
git grep -lInE '(postgres|postgresql|mongodb|mysql|redis)://[^[:space:]\"]{4,}' \
  -- ':!dist/**' 2>/dev/null | head

echo
echo "=== suspicious filenames in tracked tree ==="
git ls-files | grep -iE '(^|/)(\.env($|\.)|secrets?|credentials?|id_rsa|\.pem$|\.key$|\.kdbx$|\.pfx$|\.p12$|\.pgpass)' | head -20 || true

echo
echo "=== local .env files NOT tracked (should be present here but absent in repo) ==="
find . -maxdepth 3 \( -name '.env' -o -name '.env.*' \) -not -path './node_modules/*' -not -path './.git/*' 2>/dev/null | while read f; do
  tracked=$(git ls-files --error-unmatch "$f" 2>/dev/null && echo TRACKED || echo ok-untracked)
  echo "$tracked  $f"
done
