# Venary Stripe activation

Concrete recipe for enabling live Stripe card payments on Venary (the backend at `/var/www/VenaryService`, served as `api.vonix.network`).

## Where the secrets go

- Venary reads Stripe secrets ONLY from the systemd `EnvironmentFile` `/etc/venary.env` (mode 600).
- Required vars: `STRIPE_SECRET_KEY` (sk_...) and `STRIPE_WEBHOOK_SECRET` (whsec_...).
- `STRIPE_PUBLISHABLE_KEY` is NOT needed: Venary creates server-side Stripe-hosted Checkout Sessions, so it never loads Stripe.js / a card form.
- The current build uses THREE cells (1.21.1-fabric / 1.21.1-neoforge / 26.1.2-neoforge by default) but Stripe activation itself is not loader-dependent.

## What the code expects

- `isStripeEnvConfigured()` = both `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` present (from `stripe-settings.js`).
- `cardProcessor` must be `'stripe'` in app config for checkout/webhook to be active; selecting `stripe` does NOT provision env secrets.
- Public status flips `cardEnabled=true` only when `cardProcessor=='stripe'` AND both env secrets are present.
- Webhook route: `POST /api/donations/stripe/webhook` — mounted raw (before `express.json`) because Stripe signs the exact raw body. Handles: `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed`, `checkout.session.expired`.
- Stripe dashboard webhook endpoint URL: `https://api.vonix.network/api/donations/stripe/webhook`.

## Never store secrets in data/config.json

`server/config` runs every load/save through `stripStripeSecretsFromConfig`, which DELETES `secretKey`/`webhookSecret`/`STRIPE_SECRET_KEY` fields from the persisted config — they cannot activate anything there. Worse, `data/config.json` on-disk occasionally still carries historical credential-shaped values; a file/content search of that path can surface a live webhook secret into a transcript. The only safe storage is `/etc/venary.env`, referenced by env name only.

## Load + verify

```bash
sudoedit /etc/venary.env   # add STRIPE_SECRET_KEY / STRIPE_WEBHOOK_SECRET
sudo chown root:root /etc/venary.env
sudo chmod 600 /etc/venary.env
sudo systemctl restart venary
curl -sS http://127.0.0.1:3199/api/settings   # expect cardProcessor=stripe, cardEnabled=true
```

## Webhook secret leak response

If a `whsec_...` surfaced into a transcript, treat it as compromised: rotate it in Stripe Workbench for that endpoint, store the replacement only in `/etc/venary.env`, and ensure `data/config.json` carries no `webhookSecret`/`secretKey` field.
