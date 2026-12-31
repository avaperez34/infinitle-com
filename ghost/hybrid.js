// Ghost hybrid handshake v3: signed prekey bundle bound to identity + signed hello.
// X25519 (fallback P-256) + ML-KEM-768 (FIPS 203) where supported, combined via HKDF-SHA256
// over a transcript of the signed bundle core + hello core. ML-KEM WebCrypto is experimental
// (Node 24; browsers not yet standard) — feature-detected, classical-only labelled, never
// silently claimed PQ. Own implementation, NOT audited — audit later. No safer-than-Signal claim.
// PREKEY REUSE (honest limit): ONE reusable signed prekey (DH + ML-KEM) per bundle,
// shared with every contact and reused for every new/reset session until bundle
// expiry (30 days) — these are NOT one-time prekeys and are not rotated/deleted
// after use. Compromise of the prekey private key plus captured hellos could
// expose initial session keys; the ratchet only heals after DH ratchet steps.
import { b64, unb64, canonical, fingerprint, signData, verifyData, ensureSigningKeys, sha256Hex } from './crypto.js';
import { dhKeyPair } from './ratchet.js';
const subtle = globalThis.crypto.subtle, enc = new TextEncoder();
const BUNDLE_TTL_MS = 30 * 24 * 3600 * 1000;
export const HELLO_MAX_AGE_MS = 7 * 24 * 3600 * 1000; // matches relay queue TTL; stale/replayed hellos refused
export const HELLO_MAX_FUTURE_MS = 5 * 60 * 1000;
export async function mlkemSupported() {
  try { await subtle.generateKey({ name: 'ML-KEM-768' }, true, ['encapsulateBits', 'decapsulateBits']); return true; }
  catch { return false; }
}
const bundleCore = b => ({ v: 3, type: 'ghost-prekey-bundle', identity: b.identity, signPub: b.signPub,
  fingerprint: b.fingerprint, dhPub: b.dhPub, mlkemPub: b.mlkemPub || null, pq: !!b.pq,
  created: b.created, expires: b.expires });
// reset:true (signed) marks a deliberate session-reset hello; omitted when false so
// pre-reset hellos keep verifying. Tampering with the flag breaks the signature.
const helloCore = h => ({ v: 3, type: 'ghost-hello', from: h.from, signPub: h.signPub,
  fingerprint: h.fingerprint, ephPub: h.ephPub, kemCt: h.kemCt || null, pq: !!h.pq, created: h.created,
  ...(h.reset ? { reset: true } : {}) });
export const bundleHash = async bundle => sha256Hex(canonical(bundleCore(bundle)));
export async function generatePrekeyBundle(identity, opts = {}) {
  if (!identity?.publicJwk) throw new Error('identity required for signed prekey bundle');
  await ensureSigningKeys(identity);
  const dhPair = await dhKeyPair(opts.curve); // opts.curve forces P-256 (fallback-device simulation/tests)
  let mlkem = null;
  if (await mlkemSupported()) {
    const kp = await subtle.generateKey({ name: 'ML-KEM-768' }, true, ['encapsulateBits', 'decapsulateBits']);
    mlkem = { pub: await subtle.exportKey('jwk', kp.publicKey), priv: await subtle.exportKey('jwk', kp.privateKey) };
  }
  const now = Date.now();
  const core = bundleCore({ identity: identity.publicJwk, signPub: identity.signPubJwk,
    fingerprint: identity.fingerprint, dhPub: dhPair.pub, mlkemPub: mlkem?.pub || null,
    pq: !!mlkem, created: now, expires: now + BUNDLE_TTL_MS });
  const bundle = { ...core, sig: await signData(identity, canonical(core)),
    note: dhPair.pub.crv + (mlkem ? '+ML-KEM-768 hybrid' : ' classical only (ML-KEM unsupported here)') };
  return { dhPair, mlkem, bundle };
}
export async function verifyBundle(bundle) {
  if (!bundle || bundle.v !== 3 || bundle.type !== 'ghost-prekey-bundle') throw new Error('bad prekey bundle');
  if (!bundle.identity || !bundle.signPub || !bundle.dhPub || !bundle.sig) throw new Error('unsigned prekey bundle');
  if (Date.now() > bundle.expires) throw new Error('prekey bundle expired');
  if (!Number.isFinite(bundle.created) || bundle.created > Date.now() + 300000 || bundle.expires - bundle.created > 31*24*3600*1000) throw new Error('bundle dates invalid');
  if (!!bundle.pq !== !!bundle.mlkemPub) throw new Error('bundle pq/mlkem inconsistency');
  if (await fingerprint(bundle.identity, bundle.signPub) !== bundle.fingerprint) throw new Error('bundle identity/fingerprint mismatch');
  if (!(await verifyData(bundle.signPub, canonical(bundleCore(bundle)), bundle.sig))) throw new Error('bundle signature invalid');
  return true;
}
export async function verifyHello(hello) {
  if (!hello || hello.v !== 3 || hello.type !== 'ghost-hello') throw new Error('bad hello');
  if (!hello.from || !hello.signPub || !hello.ephPub || !hello.sig) throw new Error('unsigned hello');
  if (!Number.isFinite(hello.created) || hello.created > Date.now() + HELLO_MAX_FUTURE_MS)
    throw new Error('hello timestamp invalid/future');
  if (Date.now() - hello.created > HELLO_MAX_AGE_MS)
    throw new Error('stale hello refused (possible replay; ask sender to resend)');
  if (await fingerprint(hello.from, hello.signPub) !== hello.fingerprint) throw new Error('hello identity/fingerprint mismatch');
  if (!(await verifyData(hello.signPub, canonical(helloCore(hello)), hello.sig))) throw new Error('hello signature invalid');
  return true;
}
async function combine(parts, transcript) {
  const ikm = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let o = 0; for (const p of parts) { ikm.set(p, o); o += p.length; }
  const salt = new Uint8Array(await subtle.digest('SHA-256', enc.encode(transcript)));
  const k = await subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']);
  return new Uint8Array(await subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt,
    info: enc.encode('ghost-hybrid-sk-v3') }, k, 256));
}
async function dhBits(privJwk, pubJwk) {
  if (privJwk.crv !== pubJwk.crv) throw new Error('curve mismatch: ephemeral/ratchet curve must match peer bundle curve');
  const alg = pubJwk.crv === 'X25519' ? { name: 'X25519' } : { name: 'ECDH', namedCurve: 'P-256' };
  const priv = await subtle.importKey('jwk', privJwk, alg, false, ['deriveBits']);
  const pub = await subtle.importKey('jwk', { ...pubJwk, key_ops: [] }, alg, false, []);
  return new Uint8Array(await subtle.deriveBits({ ...alg, public: pub }, priv, 256));
}
export async function hybridInitiate(bundle, myIdentity, opts = {}) {
  await verifyBundle(bundle);
  if (!myIdentity?.publicJwk) throw new Error('identity required to sign hello');
  await ensureSigningKeys(myIdentity);
  const eph = await dhKeyPair(bundle.dhPub?.crv); // ephemeral MUST match peer bundle curve (P-256 fallback)
  const parts = [await dhBits(eph.priv, bundle.dhPub)];
  let kemCt = null;
  if (bundle.mlkemPub) {
    if (!(await mlkemSupported())) throw new Error('peer requires ML-KEM, unsupported here');
    const pub = await subtle.importKey('jwk', bundle.mlkemPub, { name: 'ML-KEM-768' }, false, ['encapsulateBits']);
    const { ciphertext, sharedKey } = await subtle.encapsulateBits({ name: 'ML-KEM-768' }, pub);
    kemCt = b64(ciphertext); parts.push(new Uint8Array(sharedKey));
  }
  const core = helloCore({ from: myIdentity.publicJwk, signPub: myIdentity.signPubJwk,
    fingerprint: myIdentity.fingerprint, ephPub: eph.pub, kemCt, pq: !!kemCt, created: Date.now(),
    reset: !!opts.reset });
  const hello = { ...core, sig: await signData(myIdentity, canonical(core)) };
  const sk = await combine(parts, canonical(bundleCore(bundle)) + canonical(core));
  return { sk, hello };
}
export async function hybridRespond(prekeys, hello) {
  await verifyHello(hello);
  if (!prekeys?.bundle) throw new Error('signed prekeys required');
  await verifyBundle(prekeys.bundle);
  const parts = [await dhBits(prekeys.dhPair.priv, hello.ephPub)];
  if (hello.kemCt) {
    if (!prekeys.mlkem) throw new Error('no ML-KEM prekey');
    const priv = await subtle.importKey('jwk', prekeys.mlkem.priv, { name: 'ML-KEM-768' }, false, ['decapsulateBits']);
    parts.push(new Uint8Array(await subtle.decapsulateBits({ name: 'ML-KEM-768' }, priv, unb64(hello.kemCt))));
  } else if (prekeys.bundle.pq) throw new Error('PQ downgrade refused: bundle offered ML-KEM, hello omitted it');
  return combine(parts, canonical(bundleCore(prekeys.bundle)) + canonical(helloCore(hello)));
}
