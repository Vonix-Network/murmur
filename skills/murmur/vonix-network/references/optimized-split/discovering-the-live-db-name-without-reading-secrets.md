# Discovering the live DB name without reading secrets

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

The secret policy forbids reading `/etc/venary.env`. To find which DB the service is actually connected to (when you don't already know):
```sh
sudo -u postgres psql -tAc "SELECT datname FROM pg_stat_activity WHERE application_name LIKE '%node%' OR usename NOT IN ('postgres') GROUP BY datname;"
```
This reveals the connected DB without touching the credentials file.
