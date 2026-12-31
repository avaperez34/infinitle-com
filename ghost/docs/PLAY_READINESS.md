# Ghost Google Play Readiness Checklist
## Must have before closed test
- [ ] Native wrapper (Capacitor/TWA) signed AAB, target API current, package id reserved
- [ ] Relay live on HTTPS domain + privacy policy URL (docs/PRIVACY.md hosted) + terms
- [ ] In-app block/report + session reset/delete (done in PWA, verify in wrapper), account/mailbox deletion path (not built yet)
- [ ] Data Safety form: E2E content not collected; metadata (fingerprint/IP/push token) declared honestly
- [ ] Content rating questionnaire (user-generated content, 18+), target audience, ads = none
- [ ] Encryption export compliance (US EAR self-classification for mass-market encryption; check FR/EU + UAE rules with counsel)
- [ ] 12 testers / 14 days closed test (new personal developer accounts), then production access request
- [ ] Store listing: screenshots, description without "safer than Signal" claim, support email
## Risks of rejection/delay
UGC moderation evidence, data-safety mismatches, broken deletion flow, deceptive security claims. All fixable; budget 2-6 weeks, not guaranteed.
## Before public launch (trust)
One-time prekeys replacing the current reusable prekey, sealed sender, evaluate libsignal migration (current ratchet is own, unaudited implementation), usable group messaging or remove groups UI, external security audit, open-source release, bug bounty, transparency report. Store copy must keep the private-beta/unaudited disclosure and make no safer-than-Signal claim.
