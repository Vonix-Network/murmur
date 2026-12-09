---
name: github-auth
description: GitHub auth setup: HTTPS tokens, SSH keys, gh CLI login.
license: MIT
author: Hermes Agent
version: 1.1.0
category: github
---

<!-- provenance: hermes-oro:github/github-auth sha256:cc2c74d876baa2e0; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# GitHub Authentication Setup

Use `gh auth login` with browser/device flow, SSH keys, or an owner-approved OS credential helper. Hermes reports auth metadata only; it never handles credential values.

## Detection Flow

When a user asks you to work with GitHub, run this check first:

```bash
# Check what's available
git --version
gh --version 2>/dev/null || echo "gh not installed"

# Check whether the approved GitHub CLI route is authenticated.
# Do not inspect credential stores, environment values, or remote URLs.
gh auth status 2>/dev/null || echo "gh not authenticated"
```

**Decision tree:**
1. If `gh auth status` shows authenticated → you're good, use `gh` for everything
2. If `gh` is installed but not authenticated → use "gh auth" method below
3. If `gh` is **not installed** → install it first (below), then go to 2. Installing the CLI needs no credential and is within standing authority.

### Installing the GitHub CLI

Auth cannot be set up without the binary, so do not stop at "not installed".

```bash
sudo pacman -S --needed github-cli     # Arch / CachyOS — package name is github-cli, NOT gh
sudo apt install gh                    # Debian / Ubuntu
brew install gh                        # macOS
```

`github-cli` is the Arch package name; `pacman -S gh` fails. After installing, confirm
`gh --version` resolves before moving on — a PATH-only failure looks identical to a
missing install.

**Verify the route actually reads the private repo, not just that a token is stored.**
`gh auth status` proves a credential exists; it does not prove scope. One read against a
known-private repo is the evidence:

```bash
gh repo view <owner>/<private-repo> --json name,visibility,defaultBranchRef
gh api "users/<owner>/repos?per_page=100&type=owner" --jq '.[] | "\(.name)\t\(.visibility)"'
```

Required scope for reading and pushing to private repos is `repo`; `read:org` covers org
listing, `workflow` covers editing workflow files. A token with only `public_repo` will
authenticate successfully and then 404 on every private repo — which reads as a permissions
bug rather than a scope gap.

---

## Canonical authentication route

**OWNER-ONLY / OUTSIDE HERMES for credential creation or registration.** Hermes may inspect metadata for existing routes, but must not generate SSH keys, display public-key material, register keys, or configure credential helpers. The owner must complete those steps externally through an approved secret-safe route; Hermes may then verify only non-sensitive status and repository identity.

Prefer, in order: owner-completed `gh auth login` with its OS-backed credential store, an owner-managed SSH key, or an approved OS credential helper. **Do not use insecure plaintext credential-store methods or token-bearing remote URLs by default.** Never ask Hermes to type, print, persist, or transmit token values. If no safe route is available, stop and request owner action.

No token-bearing credential examples belong in this skill. Use `gh auth login` with its supported browser/device flow, SSH keys, or an approved OS credential helper. **Do not run insecure plaintext credential-store setup, embed tokens in URLs, pipe token values into commands, extract tokens from files, or print environment values.** If only token-based headless setup is available, stop and request the owner to complete it outside Hermes; verify only metadata such as auth status and remote identity.

**Legacy credential examples removed.** Do not use insecure plaintext stores, token URLs, or command-line token flows. Configure identity only after a safe auth route is established.

```bash
# Required for commits — set name and email
git config --global user.name "Their Name"
git config --global user.email "their-email@example.com"
```

**Step 4: Verify**

```bash
# Test push access (this should work without any prompts now)
git ls-remote https://github.com/<their-username>/<any-repo>.git

# Verify identity
git config --global user.name
git config --global user.email
```

### Option B: SSH Key Authentication (owner-only setup)

**OWNER-ONLY / OUTSIDE HERMES.** Hermes MUST NOT generate, display, register, or configure SSH credentials. The owner must complete SSH setup externally. Hermes may verify only non-sensitive connection metadata after the owner reports setup complete.

---

## Method 2: gh CLI Authentication

**OWNER-ONLY / OUTSIDE HERMES for login and credential setup.** Hermes MUST NOT run login, credential registration, or credential-helper setup. The owner completes authentication externally; Hermes may verify only non-sensitive `gh auth status` metadata afterward.

If `gh` is installed, it handles both API access and git credentials in one step.

### Interactive Browser Login (Desktop)

```bash
# OWNER-ONLY / OUTSIDE HERMES; do not execute as a default Hermes action.
gh auth login
# Select: GitHub.com
# Select: HTTPS
# Authenticate via browser
```

### Token-based login

**STOP:** Do not pipe, paste, print, or persist a token through Hermes. The owner must complete any headless token login outside Hermes using an approved secret-safe mechanism. Hermes may verify only `gh auth status` metadata.

### Verify

```bash
gh auth status
```

---

## API access

When `gh` is unavailable, use an owner-approved secret-safe API wrapper. Hermes MUST NOT export, extract, grep, print, or transmit token values. Do not use the legacy credential-extraction helper or read `.env` values. Verify only HTTP status, response shape, and non-sensitive identity metadata.

### Helper: Detect Auth Method

Use this metadata-only decision tree; do not inspect credential stores or environment values:

```bash
if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  printf '%s\n' 'AUTH_METHOD=gh'
elif [ -n "${GITHUB_TOKEN_NAME:-}" ]; then
  printf '%s\n' 'AUTH_METHOD=approved-wrapper'
else
  printf '%s\n' 'AUTH_METHOD=none'
fi
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
- `git push` asks for password | Complete `gh auth login`, SSH, or the approved OS helper outside Hermes; never paste credentials into Hermes |
| `remote: Permission to X denied` | Recheck repository membership and owner-managed scope outside Hermes; do not print or regenerate credentials here |
| `fatal: Authentication failed` | Cached credentials may be stale — stop and request owner re-authentication through an approved route outside Hermes. Hermes must not reject, inspect, or rewrite credential-store entries. |
| `ssh: connect to host github.com port 22: Connection refused` | Owner-only: configure an approved SSH route outside Hermes, then verify non-sensitive connection metadata. Hermes must not edit SSH configuration. |
| Credentials not persisting | Complete setup through `gh auth login`, SSH, or the approved OS helper; do not use plaintext store |
| Multiple GitHub accounts | Use SSH host aliases or a supported credential manager; never use credential URLs |
| `gh: command not found` + no sudo | Install the CLI first (see the decision tree): `sudo pacman -S --needed github-cli` on Arch, `apt install gh` on Debian/Ubuntu. Only fall back to an owner-managed SSH route if the package is genuinely unavailable |
| `gh` authenticates but every private repo 404s | token lacks the `repo` scope — `public_repo` authenticates fine and then fails closed on private repos. Re-auth with `repo` |
