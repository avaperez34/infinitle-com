# Ghost — ghost.infinitle.com deploy

Status 2026-12-31: private beta, unaudited, not claimed safer than Signal.

## Architecture
- `ghost.infinitle.com` — static PWA on GitHub Pages (this repo, `CNAME` file in root). HTTPS via GitHub Pages (Let's Encrypt, automatic after DNS + custom domain; then tick **Enforce HTTPS**).
- Interim live copy: https://infinitle.com/ghost/ (same app, existing HTTPS).
- Relay cannot run on GitHub Pages (static only). Relay plan below.

## DNS record Perez adds in Spaceship (infinitle.com zone)
Spaceship → Domains → infinitle.com → DNS / Advanced DNS → Add record:

| Type | Host | Value | TTL |
|---|---|---|---|
| CNAME | `ghost` | `avaperez34.github.io` | 1800 (or Automatic) |

Do not add an A record for `ghost`, and do not change the apex records (infinitle.com A → 185.199.108–111.153, already correct). Verified 2026-12-31: `ghost.infinitle.com` is NXDOMAIN, zone is on Spaceship nameservers (launch1.spaceship.net).

## GitHub Pages steps (repo creation via website — the GitHub App cannot create repos, 403)
1. github.com/new → owner `avaperez34`, name `ghost-infinitle-com`, **Public**, no README (this package has one).
2. Upload this package's contents to the repo root (Add file → Upload files), including `CNAME` and `.nojekyll`.
3. Settings → Pages → Source: Deploy from branch `main` / root. Custom domain: `ghost.infinitle.com` (the CNAME file sets it; confirm it shows).
4. After DNS propagates (minutes–hours) and the certificate is issued: tick **Enforce HTTPS**.
5. Verify: https://ghost.infinitle.com loads the Ghost setup screen, logo visible, beta banner visible, installable via Add to Home Screen. Note: manifest icon is SVG (embedded exact logo); if Chrome refuses install prompt, add PNG 192/512 icons via web upload — binary PNGs cannot go through the GitHub connector.

## Relay endpoint plan
- Endpoint: `https://relay.ghost.infinitle.com` (app placeholder already shows this).
- Host: Oracle Always Free VM (€0) or ~€5/mo VPS; Node `relay/relay.mjs` behind Caddy (automatic HTTPS): `relay.ghost.infinitle.com { reverse_proxy localhost:8787 }`, `PORT=8787 GHOST_RELAY_DB=/data/relay.json`, VAPID env for push (`node relay/push.mjs genkeys`).
- DNS when host exists: A record Host `relay.ghost` → server IP, TTL 1800. (Spaceship host field accepts dotted sub-subdomain.)
- Then preset the relay URL in the app, test two phones end-to-end, Boby re-audit, then Play closed test.
- Relay sees ciphertext + metadata only; no plaintext, no safer-than-Signal claim until external audit.
