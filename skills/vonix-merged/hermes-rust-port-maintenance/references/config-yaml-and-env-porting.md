# Porting an env-var deployment to `config.yaml` + `.env` (Hermes semantics)

Use when a Rust port needs to match Hermes' configuration model, or when an
operator wants every setting manageable from the UI rather than from exported
environment variables.

## Read the real loader before designing anything

The Python authority is `NousResearch/hermes-agent`. Three files carry the whole
contract — read them, do not infer the behaviour from the file names:

| File | Carries |
|---|---|
| `hermes_cli/config_effective.py` | `load_user_config_effective`: user YAML → `${VAR}` expansion → managed overlay → model-key canon, no defaults merge |
| `hermes_cli/config.py` | `_ENV_REF_RE = r"\${([^}]+)}"`, `_expand_env_vars`, cache + env-ref snapshot |
| `hermes_cli/env_loader.py` | `load_hermes_dotenv`: the `.env` precedence ladder |

The Rust reference `Lumio-Research/hermes-agent-rs` is useful for its schema
types and **wrong in three places** — see "Do not copy" below.

## The semantics to reproduce

1. **`${VAR}` and `${env:VAR}` expand in string values only.** Keys and
   non-string scalars are untouched. Recursive over dicts and lists.
2. **An unresolved `${env:VAR}` warns and keeps the literal placeholder** rather
   than substituting an empty string. An empty substitution turns a missing key
   into a silent authentication failure later.
3. **`.env` loads with `override=True`** — the file beats a stale shell export.
   Then *remove* inherited keys that the file does not name, so a leftover
   `OPENAI_API_KEY` in the operator's shell cannot leak into a profile that never
   set one.
4. **A secondary env file loads *after* with `override=False`.** `.env` wins,
   but a bootstrap token from elsewhere still arrives.
5. **A project `.env` only fills gaps** when the user `.env` exists; it overrides
   shell vars only when it does not.
6. **Torn-write tolerance.** A file that fails to parse is not fatal: serve the
   last successfully parsed copy from a bounded `backups/config/*.good.*` set,
   and **never cache the recovered result under the corrupt file's signature** —
   a `fail_closed` caller must still be able to see the parse error.
7. **Cache on file signature *and* the value of every referenced env var.** File
   mtime alone cannot see a key rotation, so a rotated credential keeps serving
   the cached expansion until the process restarts.
8. **A URL containing `${VAR}` is accepted unvalidated.** It expands at runtime;
   rejecting it at load silently drops the provider.
9. **Unknown keys warn.** A hand-written config with a typo'd field should say so
   rather than look applied.

## Do not copy from the Rust port

| Divergence | Why it matters |
|---|---|
| `load_dotenv` guards with `if std::env::var(key).is_err()` | Inverted: a stale shell export beats `.env`. The operator edits `.env`, restarts, and nothing changes. |
| `${VAR}` expansion is use-site (`api_key` only), single-line, no nesting | Partial configs resolve inconsistently; a `${VAR}` in `base_url` stays literal. |
| Schema carries OAuth fields the target may not implement | Porting the struct wholesale advertises capability that does not exist. |

Take the `LlmProviderConfig` *field set* as reference (it is a good one:
`api_key` accepting `${VAR}`, `base_url`, `command` + `args` for external-process
providers, `model`, `max_tokens`, `temperature`, `extra_body`, `rate_limit`,
`credential_pool`, `oauth_token_url`). Do not take the module.

`command`/`args` is the pattern worth stealing for vendor extensibility: a
provider that is an external process needs no new enum variant.

## Inventory before you port

An env-var count is not a port plan. Split it first:

```bash
grep -rho '"PREFIX_[A-Z0-9_]*"' --include=*.rs crates/ | tr -d '"' | sort -u | wc -l
```

Then classify every name into **production**, **test/fixture**, and **dead**:

- **Test/fixture**: matches `_TEST|_FIXTURE|_UNUSED|_TORN|_INVALID|_SYNTHETIC|_RESERVED`,
  or a suite tag like `_D2_`/`_R12_`, or a crash-fixture name. These must **not**
  appear in a user-facing schema — a fixture key in the settings UI is a settings
  page lying about a feature.
- **Indirect**: a variable that names *another* variable (`*_TOKEN_ENV`,
  `*_CREDENTIAL_ENV`). It is schema input, not a schema leaf.
- **Dead**: present in the tree, read by nothing. Find them by requiring a real
  reader:

```bash
for v in $NAMES; do
  n=$(grep -rn --include=*.rs -F "\"$v\"" crates/ \
      | grep -v -e '/tests/' -e 'test' -e 'diagnostics' -e 'settings.rs' | wc -l)
  [ "$n" -eq 0 ] && echo "DEAD $v"
done
```

  A documented switch that does nothing is worse than no switch — implement it or
  delete it with a changelog line, per variable. Never carry it into the new schema
  as though it worked.

Report three numbers, not one: total, test-only, production-facing. A count that
includes fixtures overstates the port by roughly a third.

## The schema is the whitelist

A hand-maintained editable list (17 entries against 89 variables) is the defect
that makes "manage it from the UI" false. Two consequences:

- **Render controls from `GET /api/config/schema`**, not from hardcoded fields.
  A UI that hand-writes one input per known setting cannot keep up, and the gap is
  invisible — the operator sees a shorter page, not an error.
- **Patch by JSON-pointer path** (`PATCH /api/config` with a path + value)
  rather than inventing one endpoint per setting. It gives validation, atomic
  persistence, a diff to show, and a `restart_required` flag per leaf.

Every leaf needs four properties or the UI cannot be honest about it: **type**,
**default**, **restart_required**, and **secret** (the UI may report *present*,
never the value).

## Migration rules

- One-shot, dry-runnable (`config migrate --dry-run` prints the file it would write).
- Emit only the keys that were actually set — a migration that writes every default
  freezes today's defaults into the operator's file and stops future default changes
  from reaching them.
- Credentials move to `.env` as `${NAME}` references, never inlined.
- Record the mapping used (`config.yaml.migrated`) so the port is auditable.
- **Keep the old variables working through the window** and report them as
  deprecated. Silently ignoring them loses a deployment on upgrade; hard-failing on
  them blocks the upgrade entirely.

## Named provider blocks (`providers:`) — the Rust port's shape

When the port exposes a Hermes-style named-provider surface, the shape is one map
of entries plus a selector:

```yaml
providers:
  g0i:
    base_url: https://api.g0i.ai/v1
    api_key_env: G0I_API_KEY   # the variable NAME, never the value
    model: deepseek-v4.1-flash
provider: g0i
```

- **`api_key_env` stores the name of the env var, not the value.** The value lives
  in the process env or the 0600 `.env` file; a config file holding a literal key
  is a secret leak waiting to be committed.
- **Resolution precedence: explicit env > `PROVIDER` preset > YAML `providers:`
  block > built-in default.** The YAML block is the declarative baseline; env and
  preset are on-site overrides and must win over it.
- **A `provider:` name matching no entry refuses to start.** Never silently fall
  back to the first entry or to empty — "looks configured, is not" fails closed,
  the same interlock as a present-but-unparseable safety budget. Validate at
  config load, not at first request.
- **Every CLI consumer (doctor/status/serve/repl) resolves through the SAME
  constructor.** A diagnostic that builds its provider from env alone reports the
  wrong credential variable (e.g. `ZEON_API_KEY` while the YAML selector says
  `G0I_API_KEY`) and sends the operator hunting for a key that was never the
  target. One `try_from_env_with_yaml(defaults)`-style path, all callers.
- **Runtime verification is presence, not value.** The overview endpoint reports
  `key_env` (the variable name) and `key_present` (boolean) — enough to prove
  routing and credential state without ever exposing the secret.

## Verification

- A bidirectional test: every legacy variable maps to a real schema leaf AND every
  schema leaf is reachable from some variable or is documented as new-only. One
  direction alone silently drops settings.
- Mutation-prove the three interlocks: remove atomic-rename and confirm the
  torn-write test fails; invert `.env` precedence and confirm the precedence test
  fails; drop secret redaction and confirm the round-trip test fails.
- Exercise migration against a **synthetic home**, never a live profile.

## Pitfalls

- **Two sources of truth for one value is the bug, not the design.** Env-driven
  status beside a store-driven settings row produced a UI reporting an engine the
  running server was not using. Pick one authoritative source and make the other
  read it.
- **A flat key/value store cannot express nesting or references.** It looks nested
  with dotted keys but has no schema, so a typo creates a new key instead of an
  error.
- **Do not answer "same setup as Hermes" by adding fields to the existing store.**
  The ask is a file format and a precedence ladder, not more entries in the old one.
- **`${VAR}` in a design doc trips an env-existence checker.** Teach the checker to
  exempt design docs rather than exempting the file from review.
