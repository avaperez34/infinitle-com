# Ghost Privacy Policy (draft — legal review before public launch)
Last updated: 2026-12-31. Operator: [legal entity/name, contact email — fill before launch].
Ghost is a private beta with unaudited crypto; it does not claim to be safer than Signal.
## What Ghost cannot see
Message content is end-to-end encrypted on your device: signed prekey bundle + hybrid handshake (X25519, or P-256 matching the peer's bundle, plus ML-KEM-768 where your browser supports it — otherwise classical-only and labelled as such) feeding a Double Ratchet with per-message AES-256-GCM keys. The relay stores/forwards ciphertext only and cannot decrypt it. Private keys never leave your device; local data and backups are passphrase-encrypted by you. Note the beta limit: your Ghost ID contains one reusable signed prekey (not one-time prekeys), reused for new sessions until it expires (30 days).
## What the relay processes (metadata)
Mailbox fingerprint (hash of your public keys), sender fingerprint on each envelope, timestamps, envelope size, IP address (rate-limit/abuse, transient logs), push subscription endpoint if you enable notifications, block/report records you create. Your mailbox token is per-relay (a different token for each relay; only its hash is stored by that relay). Undelivered ciphertext is deleted after 7 days; delivered ciphertext is deleted on fetch. No ads, no tracking SDKs, no sale of data.
## Your controls
Block/report any contact (dropped on device + relay), disappearing messages, reset/delete a chat session in-app (next message starts a fresh session), export/delete local data, delete mailbox by contacting the operator. Reports contain no message content unless you voluntarily share a decrypted copy with the operator. Group messaging is not usable yet (key-wrap prototype only), so no group content is processed.
## Honest limits
Ghost is NOT audited yet and does not claim to be safer than Signal. Metadata (who/when) is visible to the relay; sealed sender is roadmap. Screenshots/recipients can always copy messages. Lawful-access demands: the operator can only produce metadata/ciphertext it holds.
## Children / abuse
18+ (or local age of digital consent). CSAM/illegal content: report to operator + authorities; accounts/mailboxes involved in abuse may be blocked at relay level based on reports/metadata patterns.
