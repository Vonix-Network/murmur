# Adding a control-plane module (backend for an already-shipped dashboard client)

The dashboard frequently ships a client + UI (`dashboard/src/lib/api.ts` +
`types.ts`) for a feature whose Rust backend does **not yet exist**. That's a
CRITICAL gap class in a releasability audit (dead client route → 404, or worse,
a tenant-supplied URL that a future server-side fetch would blindly hit → SSRF).
This is the canonical, fast, hand-written recipe (proven closing audit C1:
`custom_providers`, migration 0017, 2026-07-13).

## The 4 mechanical steps (in order)

1. **`control-plane/src/<feature>/mod.rs`** — the module itself.
2. **`control-plane/migrations/00NN_<feature>.sql`** — next lexical number, copy
   the RLS pattern from `0013_artifacts.sql` verbatim.
3. **Register the module in `control-plane/src/lib.rs`** — add
   `pub mod <feature>;` next to the sibling modules (parent-owned file).
4. **Mount routes in `control-plane/src/main.rs`** — TWO edits, both required:
   - add `<feature>` to the `use tecton_control_plane::{ … }` import list
     (main.rs is a *binary* that imports the lib crate by name; a bare
     `.merge(<feature>::routes())` without the import fails with
     `E0433: cannot find module or crate <feature>`), AND
   - add `.merge(<feature>::routes())` in the router builder next to
     `.merge(keys::routes())`.

Then `cd control-plane && cargo build && cargo test <feature>`. The file-tool's
`async fn not permitted in Rust 2015` lint is the documented FALSE POSITIVE —
cargo (edition 2021) is authoritative.

## Copy-template: mirror `keys/mod.rs`

`keys/mod.rs` is the reference implementation for a tenant-scoped,
secret-holding, RBAC-gated module. Reuse its skeleton exactly:

- **Module router pattern:** `pub fn routes() -> Router<AppState>` returning
  `Router::new().route("/me/<feature>", get(list).post(create)) …`. Parent
  merges it; the module never edits a parent-owned file except the two
  registration lines above.
- **Allow-list + fail-closed normalizer** for any enum-ish path/body segment
  (`normalize_provider` / `normalize_sdk`): trim+lowercase, match against a
  `const [&str; N]`, return `Option<&'static str>`, `None` → 400.
- **DTOs mirror `dashboard/src/lib/types.ts` EXACTLY** (snake_case, field order,
  `#[serde(skip_serializing_if = "Option::is_none")]` for TS `foo?`). Verify
  with a serde unit test asserting the exact JSON keys.
- **Write-only secret + manual redacting `Debug`.** The `key` field is
  `Option<String>`, `#[serde(default)]`, omitted-on-PUT keeps existing
  ciphertext. Implement `Debug` by hand so `{:?}` prints `«redacted»` for the
  key — assert it in a test (`debug_redacts_the_key`).
- **RBAC:** read handlers resolve tenant only; every mutation (create/update/
  test/delete) goes through `identity::resolve_membership` → `identity::
  require_role(role, Role::Admin)` (H-1). Assert the ordering in a pure test.
- **RLS:** all reads/writes THROUGH `db::tenant_conn(pool, tenant_id)` with an
  explicit `WHERE tenant_id = $1` (defense-in-depth). `tx.rollback().await.ok()`
  after reads, `tx.commit()` after writes.
- **Migration:** `ENABLE`+`FORCE ROW LEVEL SECURITY`, a `tenant_isolation`
  policy (`USING` + `WITH CHECK` on `current_setting('app.current_tenant',
  true)::uuid`), and — the silent-failure lesson — `GRANT SELECT,INSERT,UPDATE,
  DELETE … TO tecton_app`. Everything `IF NOT EXISTS`. Index `(tenant_id,
  created_at DESC)`.

## SSRF on any tenant-supplied URL (the C1 fix)

If the record carries a tenant-controlled URL (`endpoint_url`, webhook, panel
URL…), it MUST pass `urlguard::validate_external_url` BEFORE it is persisted
(POST **and** PUT) AND again before any `/test` or live probe. Copy the
`spawn_blocking` wrapper from `servers::validate_upsert_urls`
(`servers/mod.rs:171-190`) verbatim — urlguard resolves DNS (blocking), so keep
it off the async reactor:

```rust
let owned = raw.trim().to_string();
let res = tokio::task::spawn_blocking(move || urlguard::validate_external_url(&owned))
    .await.map_err(|_| Error::Ssrf("url validation failed".into()))?;
res.map_err(|e| Error::Ssrf(format!("endpoint_url: {e}")))?;  // -> 400
```

Re-validate the STORED url on `/test` too: a re-pointed DNS record / rebind can
turn a once-public host internal. Test with IP-literal hosts (hermetic, no DNS):
assert loopback / `169.254.169.254` metadata / RFC1918 / `http://` scheme are
all rejected, and a public literal (`https://1.1.1.1/v1`) passes.

**Redirect discipline** (write it in a comment for the future fetch author): any
code that actually FETCHES the URL and follows redirects MUST disable
transparent redirects and re-run `validate_external_url` on the `Location` of
EVERY hop — validating only the initial URL is not enough (redirect SSRF).

## Server-GENERATED secret variant (keypair, not a tenant-supplied key)

Sometimes the secret is generated server-side rather than pasted by the tenant —
e.g. `ssh_targets` (migration 0021, 2026-07-13) generates an ed25519 keypair on
registration: the PUBLIC key is returned (tenant installs it in
`authorized_keys`), the PRIVATE key is envelope-encrypted and write-only. The
`keys`/`custom_providers` skeleton still applies verbatim; the only deltas:

- **Keygen crate:** `ssh-key = { version = "0.6", default-features =
  false, features = ["ed25519","std","getrandom"] }`. Generate with
  `PrivateKey::random(&mut ssh_key::rand_core::OsRng, Algorithm::Ed25519)` —
  drive it with `ssh-key`'s OWN re-exported `rand_core::OsRng` so you don't
  couple to the workspace `rand` version. `to_openssh(LineEnding::LF)` → PEM
  private; `public_key().to_openssh()` → `ssh-ed25519 AAAA…` line;
  `public_key().fingerprint(Default::default())` → `SHA256:…`.
- **Keep keygen a PURE fn** (`generate_keypair() -> Result<…>`) so it's unit
  tested with no DB: assert the public key starts `ssh-ed25519 `, the private is
  an `-----BEGIN OPENSSH PRIVATE KEY-----` PEM, the fingerprint starts
  `SHA256:`, and two calls differ (randomness). Add a break-glass
  `public_from_private()` that parses a caller-supplied private key and re-derives
  the public/fingerprint (reject garbage → 400).
- **The private key is NOT a DTO field at all** — the public view carries only
  `public_key` + a MASKED fingerprint (`SHA256:••••wxyz`; reuse the mask-last-4
  helper shape). Assert the serialized JSON contains `ssh-ed25519` but NOT
  `PRIVATE KEY` and NOT the raw private string. Still redact the break-glass
  `private_key` request field in `Debug`.
- Envelope-encrypt the private key with AAD `format!("{tenant}:ssh-target:{id}")`
  and the single-bytea pack below; drop the plaintext immediately after.

## SSRF on a bare HOST (not a full URL)

`urlguard::validate_external_url` wants a URL, but some records carry a bare
`host` (SSH target, DB host, …). Reuse the SAME address blocklist by wrapping:
`format!("https://{host}")` then `validate_external_url_opts(&probe,
UrlGuardOpts { allow_any_port: true })` (allow_any_port because a non-443
SSH/DB port must NOT be the reason for rejection — you only care about the
resolved ADDRESS class). FIRST reject anything that isn't a bare host: if it
`contains("://") || contains('@') || contains('/')` → 400 "must be a bare
hostname or IP" (stops `https://x@internal/..` smuggling). Same spawn_blocking
wrapper, same re-validate-on-`/test` rule (DNS rebind), same hermetic IP-literal
tests (loopback/metadata/RFC1918/link-local rejected, `1.1.1.1` passes). For the
future connect path, note in a comment: re-resolve → validate the exact IP →
connect to THAT ip, and pin the host-key fingerprint (TOFU) to defeat MITM.

## Envelope-encryption storage gotcha (single bytea vs two columns)

`crypto::encrypt_secret(plaintext, aad) -> EnvelopeCiphertext { key_enc,
dek_wrapped }`. `provider_keys` stores the two halves in two columns
(`key_enc`, `dek_wrapped`). If your NEW table has only ONE `bytea` column, do
NOT naively concatenate `key_enc || dek_wrapped` — you can't split it back.
Length-prefix instead:

```rust
fn envelope_pack(ct)   -> u32-BE(key_enc.len()) || key_enc || dek_wrapped
fn envelope_unpack(b)  -> parse len, split_at; None on malformed
```

AAD must bind BOTH tenant AND the specific row id (e.g.
`format!("{tenant}:custom-provider:{id}")`) so a ciphertext copied into another
tenant's/record's row fails the GCM tag (C2 swap defense). Pre-generate the row
`id` (`Uuid::new_v4()`) before encrypting on INSERT so the AAD can bind it, then
`INSERT … RETURNING`. Store display-only `last4`; reconstruct the masked
`••••1234` from it — never decrypt for display.

`base64` gotcha in tests: `general_purpose::STANDARD.encode(..)` needs
`use base64::Engine as _;` in scope or it's `E0599 no method encode`.

## Update semantics for a partial PUT

`key_ciphertext = CASE WHEN $has_new_key THEN $new_ct ELSE key_ciphertext END`
(same for `last4` and status-reset). A metadata-only edit (no `key` in body)
keeps the existing ciphertext and status; a new key resets status to
`untested`. `UPDATE … RETURNING <public cols>`; `fetch_optional` → `None` = 404.
