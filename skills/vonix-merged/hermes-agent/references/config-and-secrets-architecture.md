# Config and secrets architecture (studied from Hermes source)

Use when designing or auditing an application's configuration layer — especially
when a user asks for "config.yaml and .env like Hermes" — or when a fixed provider
enum is blocking user extensibility.

Read the live source before relying on specifics; paths below are where the logic
lived when this was studied.

## The split: structure in YAML, secrets in env

- `config.yaml` — everything structural: providers, model routing, agents,
  platforms, feature sections.
- `.env` — secret values only. A key value never appears in YAML.
- The link is `${VAR}` expansion, so YAML says `api_key: ${OPENAI_API_KEY}` and
  the loader substitutes at read time.

This is the shape to copy for any app that needs user-editable providers. It is
what makes "users can add their own provider" possible without recompiling.

## `${VAR}` expansion

- Pattern `\${([^}]+)}` applied **recursively to string values only**; mapping
  keys and non-string scalars are untouched, so a key cannot accidentally expand.
- Two spellings: `${VAR}` and `${env:VAR}`.
- An unresolved `${env:VAR}` **warns and keeps the literal placeholder** rather
  than substituting empty. Empty would look like a valid empty credential and
  produce a confusing auth error far from the cause.
- A `${VAR}`-bearing URL is accepted **without URL validation** at load, because
  it expands at runtime. Validating early silently drops the provider — the
  config looks right and the provider is absent.

## `.env` precedence (the part most implementations get wrong)

The order is deliberate:

1. User `.env` loads with **override=True** — the file beats a stale shell export.
   A leftover `KEY=old` in the environment must not shadow the file the user
   edited.
2. A secondary bootstrap env file loads *after* with **override=False**, so the
   primary `.env` still wins but the bootstrap token is available in contexts
   with no shell state.
3. Project `.env` only **fills gaps** when the user env exists; it overrides shell
   vars only when the user env does not.
4. Known keys **missing** from the dotenv are cleared from the process env, so an
   inherited variable cannot silently leak into a profile that does not set it.

Normalise/sanitise the file (strip NULs, fix formatting) before parsing.

### A cheaper Rust port can invert this — read it, do not trust it

An independent Rust reimplementation of the same product may adopt the opposite
rule: it sets a variable only `if std::env::var(key).is_err()`, i.e. **a stale
shell export beats `.env`**. A Rust port is not automatically a faithful port,
and this difference is silent — the app starts, the key is wrong, and the failure
surfaces as a 401 from a provider the user configured correctly. If the owner
names such a port as the base, adopt its *structure* (the provider struct field
set, a `command`/`args` escape hatch for out-of-process providers) and re-derive
the *semantics* from the authoritative implementation. State explicitly which
lines you refused to copy and why.

## Provider entry schema

Recognised keys per provider entry: `base_url` / `url` / `api`, `api_key`,
`key_env`, `key_cmd`, `api_mode` / `transport`, `model` / `default_model`,
`models`, `context_length`, `rate_limit_delay`, `request_timeout_seconds`,
`extra_body`, `extra_headers`, `capabilities`, `ssl_ca_cert`, `ssl_verify`.

- Accept common camelCase aliases (`apiKey`, `baseUrl`, `apiMode`, `keyEnv`,
  `defaultModel`) so hand-written and third-party-tool configs work.
- Keep a known-keys set and **warn on an unknown key**. A silently ignored key is
  a setting the user believes is active.
- Base-URL resolution tries keys in order and warns-and-skips an invalid entry
  rather than breaking every caller — one bad provider must not take down config
  loading for the rest.
- Providers are a **mapping keyed by name**, not a fixed enum. This is the
  structure that lets a user add a vendor by editing a file.

## Load robustness: fail-open with a last-good file

- On a YAML parse error, serve the **last successfully parsed** user config
  (in-process, then the newest `backups/config/*.good.*`), so a torn mid-edit
  write never silently drops the user's overrides.
- A **recovered** result is never cached under the corrupt file's signature: a
  later caller that requests fail-closed must still see the parse error, not a
  cache hit. Getting this wrong converts a deliberate strict check into a silent
  pass.
- Cache key = file signature **and the value of every referenced env var**. File
  mtime alone cannot detect a rotated key, so without the env half a credential
  change appears not to take effect until restart.
- Managed overlay applies after user expansion, so a managed `${VAR}` resolves
  against the process environment only and cannot be re-resolved through a
  profile's secret scope.

## Designing a config layer for a new app

1. Two files, two jobs: YAML structure, env secrets. Never secret values in YAML.
2. Reference secrets as `${VAR}`; expand recursively on string values only.
3. Warn-and-keep on an unresolved reference; never substitute empty.
4. Put user-extensible collections (providers, engines, integrations) in a
   **keyed mapping**, with built-ins shipped as presets in the same schema.
   A closed enum for vendors is a compile-time gate on user freedom.
5. Keep a known-keys set and warn on unknown keys.
6. Decide failure direction per setting by *what the operator will believe*: a
   typo in a safety limit must not silently disable the limit. Prefer refuse-to-
   start and report the effective value.

   **A present-but-unparseable value is not an absent value.** Parsing with
   `parse().ok()` collapses both to `None`, so a user who writes `BUDGET_USD=5usd`
   gets an *unmetered* agent while the operator believes they set a limit — they
   discover it from the bill. Distinguish the three states explicitly (absent /
   present-and-valid / present-and-invalid) and make the third an error that
   names the variable and the rejected text. Keep a panicking constructor only as
   a thin wrapper over a fallible one for call sites with no error channel, and
   make even that path fail loudly rather than degrade.

   The same rule applies to interpreted *content*: a price table, quota or
   allow-list supplied by the user is a safety input, not a preference. Malformed
   JSON is refused with a typed error naming the field, a partial row is refused,
   and an entry that cannot be priced must not default to zero/free — "unknown"
   and "free" are opposite outcomes that a default conflates.
7. Cache on file signature plus every referenced env value.

## Porting an existing env-var deployment into this architecture

When the ask is "port our `PREFIX_*` variables into the new setup", the work is an
inventory first and a schema second. Skipping the inventory produces a schema that
silently drops settings.

1. **Count distinct names, then split test-only from production.** Grep the source
   for string literals matching the prefix (`grep -rhoE '"PREFIX_[A-Z0-9_]+"'`).
   In one real tree this was 145 names of which **48 were test fixtures, reserved
   markers, or error-path tokens** (`*_TEST_*`, `*_FIXTURE*`, `*_UNUSED*`,
   `*_DOES_NOT_EXIST*`). Shipping those in a user-facing schema is noise at best
   and an instruction that cannot work at worst. Expect roughly a third to be
   non-production.
2. **Find the real reader of each surviving name.** For every variable, grep the
   literal and drop hits in `tests/`, diagnostics, and settings-listing modules.
   A name with **zero real readers is a documented switch that does nothing** — a
   distinct defect class, not a variable to port. In that same tree seven had no
   reader at all. Decide per variable to implement or delete, and record the
   deletion; do not carry a dead flag into a new schema where it will look
   authoritative.
3. **Build one mapping table**, `env name → config path → coercion`, as a single
   source file. One table is auditable; 89 inline reads are not. Assert both
   directions in a test: every mapped name reaches a real schema leaf, and every
   schema leaf is reachable from either a mapping or a default. That two-way test
   is what proves nothing was dropped in the port.
4. **Migrate once, atomically, with a dry run.** Emit only the values actually
   set, move credentials to `.env` as `${NAME}` references rather than inlining
   them, write a `config.yaml.<...>` record of the mapping used, and leave the old
   variables working during the window — reported as deprecated, not ignored. An
   upgrade that silently stops honouring an existing variable changes agent
   behaviour with no error.
5. **Decide what the UI edits, and derive it from the schema.** A config layer
   whose only consumer is the loader is half a feature: the request is usually
   "manage it from the UI" too. Render controls from a `GET .../schema` endpoint
   and patch by JSON-pointer path, so adding a setting does not mean hand-writing
   another form field. Keep secrets out of the readable surface — expose presence,
   never value.

## Mutating a config or asset in a long-lived process

Configuration code is usually edited by a path that runs once at startup, so a
change to it looks applied while the running process still holds the old value.
The failure is not a build error; it is a badge or a limit that keeps reporting
the previous answer.

- After changing how a value is read, restart the process that reads it and read
  the effective value back through the public surface (`/api/overview`, a status
  route) before claiming the change is live. A green test suite exercises the new
  code; it does not prove the long-running instance reloaded it.
- When the process serves a shell or an asset, confirm which *binary or asset
  copy* is actually serving. A rebuilt tree plus an old process is the most
  common form of "I fixed it and nothing changed" — check the executable path and
  the framework version the health route reports, not just the source tree you
  edited.
- Do not add a field to a struct used in many hand-built literals without
  grepping **every** construction site first. The compiler reports one missing
  field per build, so fixing only what it names costs one full build cycle per
  site; in one tree that was 47 sites across six crates and two structs, and one
  naive insertion script also injected fields into `Type::from_env()` *call*
  sites because it matched the constructor name rather than a literal brace.
