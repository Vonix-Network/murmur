# Standalone Next preview notes

A Next `output: standalone` build is an application runtime, not a static export. Its `server.js` must run under a dedicated loopback service; pointing an nginx `root` at the standalone directory exposes `server.js` as downloadable JavaScript and returns 403/404 for application routes.

Validated deployment shape:

```text
accepted candidate -> unique /opt preview release -> atomic current symlink
                   -> dedicated systemd unit (non-root, loopback-only, unique port)
                   -> exact preview nginx vhost -> public HTTPS edge
```

Required runtime files include `.next/BUILD_ID`, `server.js`, `.next`, `public`, and the standalone dependency tree. Compare the source and staged file manifests before activation and keep the previous preview release/rollback tree.

The preview unit must be separate from the production dashboard unit. Use an explicit service account and a V8-compatible `MemoryDenyWriteExecute=false` override when the host's Node runtime requires JIT; preserve the remaining hardening. Verify the service PID and loopback listener before proxying.

Do not infer readiness from `/healthz` alone. Test `/`, representative app routes, disabled/unavailable routes, edge headers, dotfile/backup containment, and production isolation separately.
