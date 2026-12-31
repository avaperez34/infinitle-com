# Ghost Relay Hosting — free/cheap options (verify current terms before relying)
Relay is one dependency-free Node file (`relay/relay.mjs`), PORT env, optional GHOST_RELAY_DB JSON file. Needs HTTPS in front (reverse proxy / platform TLS) + persistent disk for queue DB.
- Oracle Cloud Always Free VM: truly free small VM, you manage TLS (Caddy) + updates. Best €0 real option.
- Fly.io / Render / Railway free or hobby tiers: easiest deploy, free tiers change/sleep — verify; sleeping relay = delayed delivery. Small paid tier (~$5/mo) is the reliable launch path.
- Cloudflare Workers: free tier generous but relay needs rewrite to Workers/Durable Objects (stateful queue) — roadmap, not drop-in.
- Any €4-6/mo VPS (Hetzner etc.): full control, Caddy auto-TLS, systemd unit. Recommended at launch.
Push: Web Push tickle implemented (relay/push.mjs, VAPID env). Android native later: FCM data-only tickle (no content), iOS APNs similarly.
Run: `PORT=8787 GHOST_RELAY_DB=/data/relay.json node relay/relay.mjs` behind Caddy `relay.example.com { reverse_proxy localhost:8787 }`.
