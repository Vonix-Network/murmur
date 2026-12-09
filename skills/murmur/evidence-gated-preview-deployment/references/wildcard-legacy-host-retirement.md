# Wildcard legacy-host retirement

Use this when an old preview hostname must be retired while wildcard DNS remains intentionally unchanged.

## Failure mode

Removing the legacy hostname's enabled nginx symlink is not a complete retirement. With wildcard DNS, requests can fall through to a generic catchall vhost and return `200` for the wrong product. That can look healthy in a basic curl check while still exposing an unintended site.

## Bounded recipe

1. Back up the old exact-host vhost and enabled-link state.
2. Confirm the canonical preview hostname, active candidate, and wildcard-DNS decision.
3. Install an exact `server_name` retirement vhost for HTTP/HTTPS.
4. Return `410 Gone` (or an explicitly approved `404`) without `proxy_pass` to the app, API, metrics, or control plane.
5. Preserve noindex and basic containment/security headers on the retirement response where applicable.
6. Run `nginx -t`; reload nginx only.
7. Verify the public edge for `/`, dotfiles, backup-like paths, and one representative old route.
8. Separately reverify the canonical preview marker, routes, and headers. DNS resolving to the host is expected and is not evidence that retirement failed.

## Evidence fields

Record the old vhost backup, exact retirement vhost, DNS unchanged, nginx syntax/reload result, public retirement statuses, canonical preview status/marker, and the absence of API/control-plane proxying on the retired hostname.
