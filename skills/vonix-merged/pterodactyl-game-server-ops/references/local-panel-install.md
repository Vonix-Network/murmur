# Local panel install/admin

Use only when the Pterodactyl panel/Wings stack is installed on the host being operated, not for the remote servercheap/kineticpanel fleet. Reconcile panel DB identity, Docker/container/volume identity, and server files before any change.

Installation or deletion is R3/R4 operational work: require evidence-gated preflight, backups where applicable, owner effect authority, and service/HTTP/DB verification. Never expose `.env` values or database credentials. Load the detailed branch only when the request explicitly concerns a local panel install/admin task.

Detailed branches: `references/local-panel-artisan-ops.md` and `references/panel-and-wings-fresh-install.md`.
