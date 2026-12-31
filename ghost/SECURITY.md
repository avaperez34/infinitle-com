# Security Policy
Report vulnerabilities privately to [security contact — fill before launch]; do not open public issues for exploitable bugs.

**Status: private beta, unaudited.** Ghost has not had an independent security
audit, uses its own Double Ratchet implementation (not libsignal), and does
not claim to be safer than Signal. No safer-than-Signal claim is made anywhere
in the app, docs, or store material.

Crypto (proven primitives only, no home-grown cipher): WebCrypto X25519
(P-256 fallback, curve-matched to the peer bundle), Ed25519 signing
(ECDSA P-256 fallback), ML-KEM-768 hybrid where WebCrypto supports it
(classical-only labelled, PQ downgrade refused), HKDF-SHA256, HMAC-SHA256
chain KDF, AES-256-GCM per message, PBKDF2 600k passphrase backups
(12+ character passphrase required for new identities).

Known limits:
- **Prekey reuse**: one reusable signed prekey per Ghost ID, shared with all
  contacts and reused for every new/reset session until bundle expiry
  (30 days) — not one-time prekeys, not rotated/deleted after use. Prekey
  private-key compromise plus captured hellos could expose initial session
  keys; initial-session forward secrecy is weaker than Signal's.
- Groups are a key-wrap prototype only (no usable group messaging, no
  per-sender authentication, no rekeying).
- Metadata (sender/recipient fingerprints, timing, size, IP) visible to the
  relay; no sealed sender. Relay tokens are per-relay.
- Legacy v1 static-DH envelopes (no forward secrecy) only for pre-bundle
  contacts, labelled, refused for bundle contacts.
- Key zeroization limited by JS/WebCrypto. ML-KEM WebCrypto is experimental.

History:
- v0.3: X25519, Double Ratchet (own implementation), ML-KEM-768 hybrid prototype.
- v0.4 (Boby-fail fixes): signed prekey bundles bound to identity fingerprint
  (swap/unsigned/expired rejected), signed hello, Double Ratchet + hybrid
  wired into app UI and relay (hello allowlisted, plaintext stripped),
  identity-bound AAD on every message, PQ-downgrade refused.
- v0.5 (Boby re-audit fixes): fingerprint hashes DH pub + signing pub together
  (re-signed attacker bundle claiming victim identity rejected), contact
  signing-key pinning, glare resolution, relay signed-challenge registration
  (anti-squat), pq/mlkem consistency + bundle date sanity, legacy v1 refused
  for bundle contacts and labelled, session status shown in UI.
- v0.6 (Boby medium caveats): ephemeral/ratchet keys curve-matched to the peer
  bundle (P-256 fallback peers work), glare replay + stale/future hello
  refused before session assignment (no rollback of a live session),
  session-reset/delete UI with signed reset hello (relay allowlist preserves
  it), per-relay mailbox tokens, service-worker precache includes
  hybrid/session/ratchet, message direction escaped in rendering, 12+
  passphrase for new identities, in-app unaudited-beta banner and
  prekey-reuse disclosure, docs/preview honesty pass (preview is mock data,
  not live).
