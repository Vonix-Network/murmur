# Grok Worker Secret-Leak Runbook (post-incident)

When a Grok worker was told to "find CORS origins / check config" it ran
`cat data/config.json` and real secret values (Stripe live key, Tebex webhook
secret, SMTP password) landed in its OWN log transcript at
`/tmp/grok-waves/<name>.log`. The repo git diff was clean (no secret committed)
but the transcript was compromised.

## Detection
After ANY worker that touched config/auth/CORS/DB connection:
```
grep -rEn "sk_live|rk_live|tebex|smtp_pass|SMTP_PASS|client_secret" \
  /tmp/grok-waves/ 2>/dev/null
```
Also check the worker's own log for an admission like
"a script printed secret values from data/config.json".

## Triage (what leaked vs what didn't)
- The leak is in the **worker log transcript**, NOT the git repo. `git diff` clean
  is NOT sufficient evidence of safety.
- Confirm the live bundle / repo has no secret: `grep -rEn "sk_live|..." src/ dist/`
  — should be empty. In the incident, the committed `data/config.json` diff only
  showed the `corsOrigins` line was added; no secret values changed.

## Action (if any secret string is found in a log)
1. Treat the transcript as COMPROMISED.
2. ROTATE the exposed credentials:
   - Stripe: rotate the live secret key in the Stripe dashboard.
   - Tebex: regenerate the webhook secret / API key.
   - SMTP: reset the mailbox/app-password.
   - Any PAT / API key the worker may have read.
3. Do NOT paste the new values anywhere; use ENV-var names only.
4. Note in the handoff that the user should rotate — do not assume the agent
   can rotate third-party dashboard secrets.

## Prevention (put in every worker prompt)
- Hard constraint: "NEVER read/print secrets: data/config.json, /etc/venary.env,
  any .env. Use ENV-var NAMES only, never values."
- Narrow the task so config probing isn't needed (e.g. pass the CORS origin to
  ADD rather than asking the worker to "find CORS origins").
- Prefer `--tools` allowlist so the worker can't freely read across the repo.
