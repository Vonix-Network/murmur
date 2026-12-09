# Wings SFTP — client-tooling quirks

Pterodactyl panels expose an **SFTP endpoint** (separate from the Client API) so users can mount or browse their game server with WinSCP / FileZilla / a custom client. The Wings daemon implements SFTP itself (Go, not OpenSSH); it ships several quirks that standard OpenSSH clients tolerate but custom clients (e.g. `russh-sftp`-based, or anything talking raw SFTP) will trip over.

This reference exists because the Skyhook SFTP client (a Tauri+Rust app) hit each of these against a live Wings server. Every quirk below is reproduced + fixed in the wild.

## Quirk 1: malformed paths slam the channel

Wings rejects paths that contain `//` (double slash), trailing slashes on non-root entries, or `.` / `..` segments mid-path — and rather than returning a soft SFTP error (`SSH_FX_FAILURE`), it **closes the SFTP channel**. The client then sees `EOF` / `channel closed` on the next op and the session is unrecoverable without reconnecting.

**Most common trigger:** mkdir at the SFTP jail root. Client computes `jail_root + "/" + name` = `"/" + "/" + "newfolder"` = `//newfolder`. OpenSSH sftpd accepts this; Wings does not.

**The fix:** normalize every remote path before sending:
- Collapse runs of `/` into a single `/`
- Strip trailing `/` unless the path is exactly `/`
- Empty string becomes `/`

In Rust (verified, used in Skyhook):
```rust
pub fn normalize_remote_path(p: &str) -> String {
    if p.is_empty() { return "/".into(); }
    let mut out = String::with_capacity(p.len());
    let mut prev = false;
    for c in p.chars() {
        if c == '/' { if !prev { out.push('/'); } prev = true; }
        else { out.push(c); prev = false; }
    }
    if out.len() > 1 && out.ends_with('/') { out.pop(); }
    out
}
pub fn join_remote(dir: &str, name: &str) -> String {
    let combined = if dir.ends_with('/') { format!("{dir}{name}") } else { format!("{dir}/{name}") };
    normalize_remote_path(&combined)
}
```

Apply this to **every** path argument before invoking SFTP — `canonicalize`, `read_dir`, `open`, `create_dir`, `metadata`, `remove`, `rename`, both sides of `rename`.

## Quirk 2: per-user concurrent SFTP session cap

Wings caps concurrent SFTP sessions per panel user (the exact number varies by Wings version; observed ~3 in 2025). Past the cap, behavior is:
- New session: SSH auth succeeds, SFTP subsystem request succeeds, but the channel is killed on the first non-trivial op (often the first `MKDIR` or `OPENDIR`).
- Older sessions: Wings garbage-collects them when the cap is exceeded, also without warning.

The failure mode looks identical to quirk 1 (`channel closed`/`EOF` on op) — so easy to misdiagnose.

**The fix in a client:** dedupe by connection at the UI layer. Clicking "Connect" on an already-open connection should focus the existing tab, NEVER spawn a second SFTP session. Implement in the session manager:

```rust
// SessionManager::connect — verified pattern
pub async fn connect(&self, conn: Connection) -> Result<SessionHandle> {
    if let Some(existing_id) = self.by_connection.lock().await.get(&conn.id) {
        if let Some(handle) = self.sessions.lock().await.get(existing_id) {
            if handle.is_live() { return Ok(handle.clone()); }
        }
    }
    // No live session — spawn a new actor.
    let actor = SessionActor::spawn(conn).await?;
    ...
}
```

UI gesture mapping should reinforce this: double-click connection → openConnection (idempotent), explicit "Open New Session" gesture only via a separate menu item.

## Quirk 3: SSH agent auth on Windows is not supported by russh-keys 0.46

The `AgentClient::connect_env()` method in `russh-keys` is Unix-only (it dials `$SSH_AUTH_SOCK`, a Unix domain socket). Windows OpenSSH agent talks over a named pipe (`\\.\pipe\openssh-ssh-agent`), which `russh-keys` 0.46 does not implement.

**The fix in a cross-platform client:** gate the agent auth branch behind `#[cfg(unix)]` and return a clear error on Windows:

```rust
AuthMethod::Agent => {
    #[cfg(unix)] {
        let mut agent = russh::keys::agent::client::AgentClient::connect_env().await?;
        // ... iterate identities, call handle.authenticate_future(...)
    }
    #[cfg(not(unix))] {
        return Err(SkyhookError::Ssh(
            "SSH agent auth on Windows is not yet supported — use key or password".into()
        ));
    }
}
```

Without the gate, Windows builds fail at `cargo check` with `connect_env not found`.

## Quirk 4: channel death detection vs. soft errors

Wings (and any SFTP server) reports both "real" SFTP errors (`SSH_FX_NO_SUCH_FILE`, `SSH_FX_PERMISSION_DENIED`) and channel-fatal errors (the channel itself died) as `Result::Err` from `russh-sftp`. The client must distinguish so it knows whether to:
- (a) show the error and continue using the session (soft)
- (b) mark the session as Degraded and start reconnect (fatal)

Pattern that works:
```rust
fn is_fatal_channel_error(msg: &str) -> bool {
    let m = msg.to_ascii_lowercase();
    m.contains("connection lost")
        || m.contains("disconnected")
        || m.contains("channel") && (m.contains("closed") || m.contains("eof") || m.contains("broken"))
        || m.contains("broken pipe")
        || m.contains("not connected")
        || m.contains("eof")
}
```

Apply after every SFTP op:
```rust
let resolved = sftp.canonicalize(path).await.map_err(|e| {
    let err = SkyhookError::Sftp(e.to_string());
    if is_fatal_channel_error(&err.to_string()) {
        self.alive.store(false, Ordering::Relaxed);  // -> Degraded
    }
    err
})?;
```

The `alive` AtomicBool surfaces to the UI as a red tab dot + Reconnect banner.

## Quirk 5: large logs reject `GET /files/contents`

Not strictly SFTP, but related when a client also uses the Pterodactyl HTTP API to fetch logs: `GET /api/client/servers/<sid>/files/contents?file=/logs/latest.log` returns HTTP 400 (`FileSizeTooLargeException`) above a size threshold. Use `GET /files/download` to get a one-shot signed wings URL and stream the bytes.

## Acceptance criteria for a "production-grade" Wings-compatible SFTP client

When building or evaluating a client for use against Pterodactyl panels:

- [ ] Every path argument runs through a normalizer before SFTP send.
- [ ] mkdir at jail root (`/`) succeeds without killing the channel.
- [ ] Repeated "Connect" gestures focus the existing session — never stack.
- [ ] Channel death is detected and surfaces as a Reconnect path, not a silent zombie.
- [ ] Op queue serializes concurrent UI calls onto the single SFTP channel.
- [ ] Cross-platform builds: agent auth gated behind `#[cfg(unix)]`.
- [ ] Auto-reconnect with backoff (1s/2s/5s tested) on transient channel loss.

The Skyhook v0.2.0 release implements all of these — see https://github.com/Vonix-Network/Skyhook for a reference implementation.
