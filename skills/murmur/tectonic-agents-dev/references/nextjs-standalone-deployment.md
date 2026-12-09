# Next.js 16 Standalone Deployment

## Build output structure

Next.js 16 standalone builds produce this layout in `.next/`:

```
.next/
├── standalone/          # Self-contained server (server.js + node_modules)
├── static/              # Static assets (CSS, JS chunks, images)
└── ...                  # Build cache, traces
```

The `standalone/` directory contains a minimal `node_modules` and `server.js`, but **the server expects to find build artifacts in `./.next/` relative to its working directory**. Copying only `standalone/` will fail with:

```
Error: Could not find a production build in the './.next' directory.
```

## Correct deployment procedure

### Control-plane (Rust binary)

```bash
# Binary already built in releases/<hash>/
RELEASE_DIR="/opt/tecton-control-plane/releases/<commit-hash>"
cd /opt/tecton-control-plane && ln -sfn "$RELEASE_DIR" current
sudo systemctl restart tecton-control-plane
```

### Dashboard (Next.js standalone)

```bash
# 1. Build from source
cd /root/DEV/tectonic-agents/dashboard
NEXT_PUBLIC_USE_MOCK=0 npm run build

# 2. Create release directory
RELEASE_NAME="TECTONIC-<LABEL>-$(date +%Y%m%d-%H%M)"
RELEASE_DIR="/opt/tecton-dashboard/releases/$RELEASE_NAME"
mkdir -p "$RELEASE_DIR"

# 3. Copy FULL .next directory (not just standalone/)
cp -a .next "$RELEASE_DIR/"
cp -a node_modules "$RELEASE_DIR/"
cp package.json "$RELEASE_DIR/"
cp .next/standalone/server.js "$RELEASE_DIR/"

# 4. Update symlink and restart
cd /opt/tecton-dashboard && ln -sfn "releases/$RELEASE_NAME" current
sudo systemctl reset-failed tecton-dashboard
sudo systemctl start tecton-dashboard
```

## Pitfalls

### Missing `.next` directory causes startup failure

**Symptom:** Service starts then immediately exits with:
```
Error: Could not find a production build in the './.next' directory.
```

**Cause:** Only the `standalone/` folder was copied; Next.js server needs the full `.next/` tree for build manifests, static assets, and route metadata.

**Fix:** Copy the entire `.next/` directory, not just `.next/standalone/`. The `standalone/` folder is an optimization for Docker deployments where you want a minimal image — it is NOT a self-contained deployment unit on bare-metal systemd.

### Old release still active after symlink update

**Symptom:** `current` symlink points to new release but service serves old content.

**Cause:** Service wasn't restarted after symlink change, or systemd cached the old path.

**Fix:** Always run `sudo systemctl restart <service>` after updating the `current` symlink. Use `readlink -f /opt/tecton-dashboard/current` to verify the target before restarting.

### Disk-full during Rust compilation

**Symptom:** `cargo build --release` fails with `No space left on device (os error 28)`.

**Cause:** Rust compilation generates large intermediate artifacts in `target/` that can fill disk even if final binary is small.

**Fix:** Clean old build artifacts before rebuilding:
```bash
cd /root/DEV/tectonic-agents/control-plane
cargo clean  # removes target/
df -h /      # verify space before rebuild
```

Or use background builds with disk monitoring:
```bash
du -sh control-plane/target/  # check size before building
```

## Verification checklist

After deploying either component:

1. **Symlink target matches intended release:**
   ```bash
   readlink -f /opt/tecton-control-plane/current
   readlink -f /opt/tecton-dashboard/current
   ```

2. **Service is active:**
   ```bash
   sudo systemctl status tecton-control-plane --no-pager
   sudo systemctl status tecton-dashboard --no-pager
   ```

3. **Health endpoints respond:**
   ```bash
   curl -sS http://127.0.0.1:8088/healthz  # control-plane
   curl -sS https://tectonicagents.net/     # dashboard (public)
   ```

4. **No stale processes:**
   ```bash
   ps aux | grep tecton-control-plane | grep -v grep
   ps aux | grep next-server | grep -v grep
   ```
