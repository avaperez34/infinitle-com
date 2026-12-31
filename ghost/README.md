# <img src="logo.svg" alt="Ghost logo" width="32" height="32"> Ghost — private messaging (private beta, unaudited)

Real working E2E-encrypted messenger core for private-beta testing. No phone
number, no account server, keys never leave the device. **Unaudited crypto,
own Double Ratchet implementation (not libsignal), and not claimed safer
than Signal** — the app shows this warning in-app. Do not rely on Ghost yet
for high-risk communication.

## Run
- Web/PWA: serve this folder over HTTPS (or localhost): `npm run serve` → open, "Add to Home Screen" on Android = installable app.
- Tests: `npm test` (21/21: 1-to-1 roundtrip/tamper/wrong-recipient, group key wrap, passphrase backup, disappearing purge, hybrid handshake, ratchet ping-pong/out-of-order/replay/tamper, signed bundle/hello forgery, relay auth/block/report/plaintext-stripping, P-256 cross-curve sessions, glare-replay/stale-hello refusal, signed session reset, per-relay tokens, UI/docs honesty guards).
- `preview.html` is a static design mockup with mock data only — not live, not the app.

## What works now
- Identity: X25519 keypair (P-256 fallback where WebCrypto lacks X25519) + Ed25519 signing key (ECDSA P-256 fallback), generated on-device. Fingerprint hashes DH pub + signing pub together; verify contacts in person; contact signing keys are pinned.
- Sessions (wired into the app UI): share your Ghost ID (includes a signed prekey bundle), add a contact (bundle verified), first message runs the hybrid handshake + Double Ratchet via `session.js`, through the relay or a pasted envelope. Sessions persist in passphrase-encrypted local state. Session status (ML-KEM hybrid / classical only / legacy) is shown in the chat header.
- Hybrid handshake: X25519 (or P-256 matching the peer bundle curve) + **ML-KEM-768** (FIPS 203) where WebCrypto supports it, combined via HKDF-SHA256 over a signed transcript. ML-KEM WebCrypto is experimental (Node 24; browsers not yet standard) — feature-detected, classical-only is labelled, never silently claimed as PQ, and PQ downgrade is refused.
- Double Ratchet (`ratchet.js`, Signal-spec design, own implementation): DH ratchet + HMAC chain KDF, per-message AES-256-GCM keys deleted after use, skipped-message keys (capped 1000), out-of-order delivery, replay rejected, clone-and-commit so forged envelopes don't desync a session. Identity-bound AAD on every message.
- Glare + reset: simultaneous first messages resolve deterministically; replayed/stale (>7 days) hellos are refused before any session is replaced, so a captured hello cannot roll back a live session. **Reset / delete session** button in the chat view deletes the local session; the next message carries a signed reset hello that replaces the peer's session.
- P-256 fallback peers: ephemeral and ratchet keys are generated on the peer bundle's curve, so an X25519-capable device can initiate to a P-256-only peer's bundle. (Reverse limit: a P-256-only device still cannot use an X25519 bundle — that peer would need to share a P-256 bundle, which the UI cannot force yet.)
- Legacy v1 envelopes (static DH, no forward secrecy) only for pre-bundle contacts, labelled in the UI, and refused for bundle contacts.
- Disappearing messages (1 min / 1 h / 24 h, auto-purged), encrypted-at-rest local data + export/restore backup (PBKDF2 600k + AES-GCM; new identities require a 12+ character passphrase, existing passphrases still unlock).
- Offline PWA shell (service worker precaches the full client incl. hybrid/session/ratchet modules).
- **Relay (relay/relay.mjs)**: ciphertext-only store-and-forward, signed-challenge mailbox registration (anti-squat), per-relay mailbox tokens (each relay gets its own token), fetch-and-delete, 7-day expiry, rate/size/queue caps, strict envelope allowlist (smuggled plaintext stripped), block (silent drop) + report (no plaintext), Web Push tickle (VAPID, no payload). Client: connect relay, send/poll, block/report buttons.
- Docs: docs/PRIVACY.md, MODERATION.md, HOSTING.md, OPEN_SOURCE.md, PLAY_READINESS.md, SECURITY.md.

## Honest limits (private beta, not Signal)
- **Prekey reuse**: each Ghost ID carries ONE reusable signed prekey (DH + ML-KEM), shared with every contact and reused for every new/reset session until bundle expiry (30 days). These are **not one-time prekeys** and are not rotated or deleted after use. Compromise of the prekey private key plus captured hellos could expose initial session keys, so initial-session forward secrecy is weaker than Signal's; the ratchet heals after DH ratchet steps. Disclosed in-app too.
- **Groups are a key-wrap prototype only**: a random AES-256 group key can be wrapped per member (`crypto.js`), but there is no usable group messaging — no group send/receive in the UI, no per-sender authentication, no membership changes/rekeying. The Groups drawer only creates/stores a wrapped key locally.
- **Relay built, not hosted yet** — needs an HTTPS domain/host (options in docs/HOSTING.md). Until hosted, delivery is envelope paste / same-device / local relay.
- Metadata (who/when) is visible to the relay; no sealed sender, no calls, no media, no multi-device sync yet.
- **No independent security audit** — required before any public launch or comparative security claim. Key zeroization is limited by JS/WebCrypto.
- APK: no Java/Android SDK in this environment, so no APK built here. PWA installs on Android today; native wrapper (Capacitor/TWA) + Play closed test is the packaging step once a relay is hosted.
- Legal: lawful-use terms, abuse/report flow, and jurisdiction review needed before public release (encryption export, lawful-access demands vary by country).

## Roadmap to real launch
1. Host the relay (ciphertext only) + offline queue + push notifications.
2. One-time prekeys with rotation/deletion (replace the reusable prekey), sealed sender, and evaluate libsignal migration.
3. Usable group messaging (sender authentication, rekeying) or remove the groups UI.
4. Media (encrypted blobs), voice notes, then calls (WebRTC + TURN).
5. Native Android/iOS wrappers, store listings, external audit, bug bounty.

## History
- v0.3: X25519, Double Ratchet, ML-KEM-768 hybrid prototype.
- v0.4: signed prekey bundles + signed hello, ratchet/hybrid wired into app UI and relay, identity-bound AAD, PQ-downgrade refused.
- v0.5 (Boby re-audit): fingerprint binds signing key, contact key pinning, glare resolution, relay signed-challenge registration, legacy downgrade refused for bundle contacts.
- v0.6 (Boby medium caveats): P-256 cross-curve ephemeral/ratchet keys, glare replay/stale-hello refusal before session assignment, session-reset/delete UI with signed reset hello, in-app unaudited-beta banner + prekey-reuse disclosure, per-relay tokens, SW precache completed, message-direction escaping, 12+ passphrase for new identities, docs/preview honesty pass.
