# SSRF-safe external-URL validator (`src/urlguard/mod.rs`)

Reference for §3c. A tenant-supplied URL (`modpack_url`, `panel_url`, a panel
connection's `detail`) will be FETCHED server-side later. Validate at the API
boundary and reject with 400 BEFORE persisting. Fail CLOSED.

## Public API

```rust
pub fn validate_external_url(raw: &str) -> Result<(), UrlGuardError>;      // strict default
pub fn validate_external_url_opts(raw: &str, opts: UrlGuardOpts) -> Result<(), UrlGuardError>;
pub fn internal_ip_reason(ip: IpAddr) -> Option<&'static str>;             // PURE, unit-tested

pub struct UrlGuardOpts { pub allow_any_port: bool }   // Default: false (443 only)

pub enum UrlGuardError {
    Unparsable, SchemeNotHttps, UserinfoPresent, MissingHost,
    Unresolvable, InternalAddress(&'static str), DisallowedPort(u16),
}
```

## Rule order (inside `validate_external_url_opts`)

1. `Url::parse(raw.trim())` → `Unparsable`. Use `reqwest::Url` — reqwest
   re-exports the `url` crate; **do not add a redundant direct `url` dep**.
2. `url.scheme() != "https"` → `SchemeNotHttps` (kills http/file/gopher/ftp/data).
3. `!url.username().is_empty() || url.password().is_some()` → `UserinfoPresent`
   (blocks `https://metadata@evil/` credential smuggling).
4. `url.host_str()` absent/empty → `MissingHost`.
5. port = `url.port().unwrap_or(443)`; if `!allow_any_port && port != 443` →
   `DisallowedPort(port)`.
6. resolve host → IPs; empty → `Unresolvable`; any IP with
   `internal_ip_reason(ip).is_some()` → `InternalAddress(reason)`.

## Host resolution — hermetic test trick

`resolve_host(host, port)`: strip IPv6 brackets (`[::1]`→`::1`); try
`bare.parse::<IpAddr>()` FIRST (IP-literal path, **no network** — this is what
unit tests drive); only if that fails fall back to `(host, port).to_socket_addrs()`.
`localhost` still resolves via the hosts file (no egress) and reliably maps to
loopback, so a `rejects_localhost` test is safe.

## The blocklist (PURE — `internal_ip_reason`)

IPv4 (check metadata FIRST for a clear reason string):
- `169.254.169.254` → `"cloud metadata endpoint"`
- `is_loopback()` (127/8) → `"loopback"`
- `is_link_local()` (169.254/16) → `"link-local"`
- `is_private()` (10/8, 172.16/12, 192.168/16) → `"private (RFC1918)"`
- `is_unspecified()` (0.0.0.0) → `"unspecified"`; `is_broadcast()` → `"broadcast"`
- CGNAT 100.64.0.0/10: `o[0]==100 && (o[1]&0xC0)==0x40` → `"shared address space (CGNAT)"`

IPv6:
- `is_loopback()` (::1) → `"loopback"`; `is_unspecified()` (::) → `"unspecified"`
- link-local `fe80::/10`: `(seg[0] & 0xffc0) == 0xfe80` → `"link-local"`
- unique-local `fc00::/7`: `(seg[0] & 0xfe00) == 0xfc00` → `"unique-local"`
- **IPv4-mapped/compatible**: `ip.to_ipv4()` then re-run the v4 blocklist — else
  `::ffff:127.0.0.1` sneaks loopback past the v6 checks.

Public IP → `None`.

## Call-site wiring (async handler)

Host resolution is blocking — never run it on the reactor:

```rust
let owned = raw.trim().to_string();
let res = tokio::task::spawn_blocking(move || urlguard::validate_external_url(&owned))
    .await.map_err(|_| ServerError::Ssrf("url validation failed"))?;
res.map_err(|e| ssrf_err(field, e))?;   // maps UrlGuardError -> module 400 enum
```

Validate every URL field in BOTH create and update handlers, AFTER the RBAC
gate, BEFORE the DB write. For connections, only validate `detail` when
`kind == "panel"`.

## Redirect discipline (document, don't skip)

The validator checks the URL AS SUBMITTED. Any future redirect-following fetch
MUST disable transparent redirects and RE-RUN `validate_external_url` on every
hop's `Location` — validating only the first URL is insufficient (redirect
SSRF / TOCTOU). State this in the module docs AND at each call site.

## Hermetic `#[cfg(test)]` list (all IP-literal, no network except localhost)

- reject `http://`, `file:///…`, `gopher://`, `ftp://`, `data:…` → `SchemeNotHttps`
- reject `"not a url"` → `Unparsable`
- reject `https://user:pass@1.1.1.1`, `https://metadata@1.1.1.1` → `UserinfoPresent`
- reject `https://1.1.1.1:8080` → `DisallowedPort(8080)`; accept it with `allow_any_port`
- reject `169.254.169.254` → metadata; `127.0.0.1` / `[::1]` → loopback
- reject `10.x` / `172.16-31.x` / `192.168.x` → RFC1918
- reject `169.254.10.10` / `[fe80::1]` → link-local; `[fc00::1]` / `[fd12:3456::1]` → unique-local
- reject `0.0.0.0` → unspecified; `100.64.0.1` → CGNAT; `[::ffff:127.0.0.1]` → loopback
- accept `https://1.1.1.1`, `https://1.1.1.1:443/path?q=1`, `https://[2606:4700:4700::1111]`
- reject `https://localhost` → loopback (hosts-file resolve, no egress)
- `internal_ip_reason` returns `None` for 1.1.1.1 / 8.8.8.8 / 2606:4700:4700::1111
