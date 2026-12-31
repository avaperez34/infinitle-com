# Ghost Moderation & Abuse Policy
- In-app: Block (device + relay silent drop), Report (reason only, no plaintext), disappearing messages.
- Relay operator can: rate-limit IPs, cap envelope size/queue, block fingerprints/IPs after repeated credible reports, delete queued ciphertext, respond to lawful orders with metadata/ciphertext only.
- Operator cannot read E2E content; moderation is metadata/report-driven, like Signal. Voluntary user-submitted evidence is the only content review path.
- Escalation: spam burst → rate-limit → fingerprint block → IP block. CSAM reports → preserve metadata, report to NCMEC/local authority, block immediately.
- Transparency: publish periodic counts (reports, blocks, lawful requests) once a relay is hosted/public. Group messaging is not usable yet (key-wrap prototype only), so moderation currently covers 1-to-1 abuse reports only.
