#!/usr/bin/env bash
# Pre-push audit: simulates what `git add -A` would stage given the local
# .gitignore, then scans those candidate paths for secrets. Reports filenames
# and counts only.
set -u
cd "${1:?repo path required}"

# Build the staged file list WITHOUT touching the repo: use a throwaway
# git index to honor .gitignore exactly as a real `git add` would.
WORK=$(mktemp -d)
trap "rm -rf $WORK" EXIT
GIT_DIR="$WORK/.git" git init -q
GIT_DIR="$WORK/.git" GIT_WORK_TREE="$PWD" git add -A 2>/dev/null
LIST=$(GIT_DIR="$WORK/.git" git ls-files)

echo "=== file count that would be committed ==="
echo "$LIST" | wc -l

echo
echo "=== suspicious filenames in staged set ==="
echo "$LIST" | grep -iE '(^|/)(\.env($|\.)|secrets?|credentials?|id_rsa|\.pem$|\.key$|\.kdbx$|\.pfx$|\.p12$|\.pgpass|\.sqlite|\.db$|secret$)' | head -20 || true

echo
echo "=== local .env / secret files present on disk (whether staged or not) ==="
find . -maxdepth 4 \( -name '.env' -o -name '.env.*' -o -name 'secret' -o -name '*.kdbx' -o -name '*.pem' -o -name '*.key' \) \
  -not -path './node_modules/*' -not -path './.git/*' -not -path './.venv/*' -not -path './target/*' 2>/dev/null | while read f; do
  if echo "$LIST" | grep -Fxq "${f#./}"; then echo "STAGED!!  $f"; else echo "ignored   $f"; fi
done

# Now scan only files that WOULD be committed, for secret patterns.
# We use the live working tree but limit to the staged path list.
echo
echo "=== known-prefix scan (filenames only) within staged set ==="
echo "$LIST" | while read f; do
  [ -f "$f" ] || continue
  case "$f" in
    *.png|*.jpg|*.jpeg|*.gif|*.webp|*.ico|*.svg|*.woff|*.woff2|*.ttf|*.otf|*.eot|*.lock) continue ;;
    *package-lock.json|*Cargo.lock) continue ;;
  esac
  if LC_ALL=C grep -qIE 'sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]+|AIza[0-9A-Za-z_-]{30,}|hf_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{20,}' "$f" 2>/dev/null; then
    echo "  $f"
  fi
done

echo
echo "=== explicit secret-key assignments (filenames only) within staged set ==="
echo "$LIST" | while read f; do
  [ -f "$f" ] || continue
  case "$f" in
    *.png|*.jpg|*.jpeg|*.gif|*.webp|*.ico|*.svg|*.woff|*.woff2|*.ttf|*.otf|*.eot|*.lock) continue ;;
    *package-lock.json|*Cargo.lock) continue ;;
  esac
  if LC_ALL=C grep -qIE '(password|passwd|api[_-]?key|auth[_-]?token|access[_-]?token|private[_-]?key|client[_-]?secret)[[:space:]]*[:=][[:space:]]*[A-Za-z0-9_/+=-]{12,}' "$f" 2>/dev/null; then
    echo "  $f"
  fi
done

echo
echo "=== DB connection URIs (filenames only) within staged set ==="
echo "$LIST" | while read f; do
  [ -f "$f" ] || continue
  case "$f" in *.png|*.jpg|*.svg|*.woff*) continue ;; esac
  if LC_ALL=C grep -qIE '(postgres|postgresql|mongodb|mysql|redis)://[^[:space:]]{4,}' "$f" 2>/dev/null; then
    echo "  $f"
  fi
done
