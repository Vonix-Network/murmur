# Preview release readability

The preview systemd unit runs as a non-root user (observed: `User=tecton-dashboard`). Stage files as `644` files / `755` directories, matching a known-good prior release.

Do **not** `chmod 750` `server.js` just because it is an executable. Node must **open/read** the file. `750 root:root` yields:

```text
Error: EACCES: permission denied, open '.../server.js'
tectonic-preview.service: Start request repeated too quickly.
```

`systemctl is-active` can briefly report `active` while `127.0.0.1:<port>` refuses. That is not an edge failure.

## Recovery

1. Compare `stat` of the new `server.js` against the rollback release.
2. Walk the staged tree to `644`/`755`.
3. `systemctl reset-failed <preview-unit>`.
4. Restart **only** the preview unit.
5. Re-prove loopback listen, then public edge.
6. Confirm production dashboard/control-plane PIDs and start times are unchanged.

Production isolation remains mandatory. This does not authorize production publication.
