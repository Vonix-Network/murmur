#!/usr/bin/env bash
# The helper reports route metadata only. It is not an environment initializer and
# MUST NOT be sourced to export account, repository, or credential-derived values.
# Run it directly when a metadata report is needed.

set -u
GH_AUTH_METHOD="none"
GH_USER=""

if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    GH_AUTH_METHOD="gh"
    # Metadata-only identity; do not export or persist the returned account name.
    _gh_user=$(gh api user --jq '.login' 2>/dev/null || true)
else
    # A token, .env file, or git credential store is deliberately not inspected.
    GH_AUTH_METHOD="owner-approved-wrapper-required"
fi

GH_OWNER=""
GH_REPO=""
GH_OWNER_REPO=""
# Ask git for a sanitized remote identity without retaining a complete URL.
# The shell never stores raw remote output; awk emits only owner/repo after
# rejecting userinfo and non-GitHub hosts.
_git_remote_identity() {
    git remote get-url --push origin 2>/dev/null | awk '
        /@/ { next }
        /^https?:\/\// { sub(/^https?:\/\//, "") }
        !/^(github\.com[:\/])/ { next }
        { sub(/^github\.com[:\/]/, ""); sub(/\.git$/, ""); if ($0 ~ /^[^\/]+\/[^\/]+$/) print $0 }
    '
}
_identity=$(_git_remote_identity || true)
case "$_identity" in
    */*)
        GH_OWNER=${_identity%%/*}
        GH_REPO=${_identity#*/}
        GH_OWNER_REPO="$GH_OWNER/$GH_REPO"
        ;;
esac
unset _identity

printf 'GitHub Auth: %s\n' "$GH_AUTH_METHOD"
[ -n "$GH_USER" ] && printf 'User: %s\n' "$GH_USER"
[ -n "$GH_OWNER_REPO" ] && printf 'Repo: %s\n' "$GH_OWNER_REPO"
[ "$GH_AUTH_METHOD" = "none" ] && printf '%s\n' 'Authentication requires owner setup outside Hermes.'

export GH_AUTH_METHOD GH_USER GH_OWNER GH_REPO GH_OWNER_REPO
