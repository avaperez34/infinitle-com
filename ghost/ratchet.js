// Ghost Double Ratchet (Signal-spec design, own implementation — NOT audited, NOT libsignal).
// Primitives: X25519 (fallback P-256) DH, HKDF-SHA256 root KDF, HMAC-SHA256 chain KDF (0x01/0x02),
// AES-256-GCM per message. Forward secrecy: chain/message keys deleted after use; skipped keys capped.
// Audit later (Perez decision 2026-12-31): do not claim "safer than Signal".
import { b64, unb64 } from './crypto.js';
const subtle = globalThis.crypto.subtle, enc = new TextEncoder(), dec = new TextDecoder();
const MAX_SKIP = 1000;

// Curve-matched keypair: when the peer's bundle/ratchet pub is P-256 (their device
// lacked X25519), our ephemeral/ratchet key MUST be P-256 too — generating X25519
// locally would make every DH throw 'curve mismatch' (Boby caveat 1). No arg =
// local preference (X25519 first, P-256 fallback where unsupported).
export async function dhKeyPair(curve) {
  if (curve && curve !== 'X25519' && curve !== 'P-256') throw new Error('unsupported DH curve: ' + curve);
  if (curve !== 'P-256') {
    try { const kp = await subtle.generateKey({ name: 'X25519' }, true, ['deriveBits']);
      return { pub: pick(await subtle.exportKey('jwk', kp.publicKey)), priv: await subtle.exportKey('jwk', kp.privateKey) };
    } catch { if (curve === 'X25519') throw new Error('peer requires X25519, unsupported here'); }
  }
  const kp = await subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
  return { pub: pick(await subtle.exportKey('jwk', kp.publicKey)), priv: await subtle.exportKey('jwk', kp.privateKey) };
}
const pick = j => j.crv === 'X25519' ? { kty: j.kty, crv: j.crv, x: j.x } : { kty: j.kty, crv: j.crv, x: j.x, y: j.y };
const alg = j => j.crv === 'X25519' ? { name: 'X25519' } : { name: 'ECDH', namedCurve: 'P-256' };
async function dh(privJwk, pubJwk) {
  if (privJwk.crv !== pubJwk.crv) throw new Error('curve mismatch');
  const priv = await subtle.importKey('jwk', privJwk, alg(privJwk), false, ['deriveBits']);
  const pub = await subtle.importKey('jwk', { ...pubJwk, key_ops: [] }, alg(pubJwk), false, []);
  return new Uint8Array(await subtle.deriveBits({ ...alg(pubJwk), public: pub }, priv, 256));
}
async function hkdf(ikm, salt, info, len) {
  const k = await subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']);
  return new Uint8Array(await subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt, info: enc.encode(info) }, k, len * 8));
}
async function kdfRk(rk, dhOut) { const o = await hkdf(dhOut, rk, 'ghost-ratchet-root-v2', 64); return [o.slice(0, 32), o.slice(32)]; }
async function hmac(key, byte) {
  const k = await subtle.importKey('raw', key, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return new Uint8Array(await subtle.sign('HMAC', k, new Uint8Array([byte])));
}
const kdfCk = async ck => [await hmac(ck, 2), await hmac(ck, 1)]; // [next chain, message key]
async function msgKey(mk) {
  const raw = await hkdf(mk, enc.encode('ghost-msg-v2'), 'aes-256-gcm', 32);
  return subtle.importKey('raw', raw, { name: 'AES-GCM' }, false, ['encrypt', 'decrypt']);
}
const samePub = (a, b) => a && b && a.crv === b.crv && a.x === b.x && a.y === b.y;
const skipId = (pub, n) => pub.x + ':' + n;

// sk: Uint8Array(32) shared secret from handshake (hybrid.js or classical DH).
export async function ratchetInitAlice(sk, bobRatchetPub) {
  const dhs = await dhKeyPair(bobRatchetPub?.crv); // match peer bundle curve (P-256 fallback peers)
  const [rk, cks] = await kdfRk(sk, await dh(dhs.priv, bobRatchetPub));
  return { rk: b64(rk), cks: b64(cks), ckr: null, dhs, dhr: bobRatchetPub, ns: 0, nr: 0, pn: 0, skipped: {} };
}
export function ratchetInitBob(sk, bobRatchetPair) {
  return { rk: b64(sk), cks: null, ckr: null, dhs: bobRatchetPair, dhr: null, ns: 0, nr: 0, pn: 0, skipped: {} };
}
export async function ratchetEncrypt(st, text, aad = '') {
  if (!st.cks) throw new Error('no sending chain yet (receive first)');
  const [next, mk] = await kdfCk(new Uint8Array(unb64(st.cks))); st.cks = b64(next);
  const header = { dh: st.dhs.pub, pn: st.pn, n: st.ns++ };
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = await subtle.encrypt({ name: 'AES-GCM', iv, additionalData: enc.encode(aad + JSON.stringify(header)) },
    await msgKey(mk), enc.encode(text));
  return { v: 2, type: 'ghost-ratchet', header, iv: b64(iv), ct: b64(ct) };
}
async function trySkipped(st, env, aad) {
  const id = skipId(env.header.dh, env.header.n);
  if (!(id in st.skipped)) return null;
  const mk = new Uint8Array(unb64(st.skipped[id])); delete st.skipped[id];
  return dec.decode(await subtle.decrypt({ name: 'AES-GCM', iv: unb64(env.iv),
    additionalData: enc.encode(aad + JSON.stringify(env.header)) }, await msgKey(mk), unb64(env.ct)));
}
async function skipUntil(st, until) {
  if (!st.ckr) return;
  if (until - st.nr > MAX_SKIP) throw new Error('too many skipped messages');
  while (st.nr < until) {
    const [next, mk] = await kdfCk(new Uint8Array(unb64(st.ckr))); st.ckr = b64(next);
    st.skipped[skipId(st.dhr, st.nr++)] = b64(mk);
    if (Object.keys(st.skipped).length > MAX_SKIP) delete st.skipped[Object.keys(st.skipped)[0]];
  }
}
async function dhRatchet(st, header) {
  st.pn = st.ns; st.ns = 0; st.nr = 0; st.dhr = header.dh;
  let [rk, ckr] = await kdfRk(new Uint8Array(unb64(st.rk)), await dh(st.dhs.priv, st.dhr));
  st.rk = b64(rk); st.ckr = b64(ckr);
  st.dhs = await dhKeyPair(st.dhr?.crv); // match peer ratchet curve, not local preference
  [rk, st.cks] = await kdfRk(rk, await dh(st.dhs.priv, st.dhr)).then(([a, b]) => [a, b64(b)]);
  st.rk = b64(rk);
}
export async function ratchetDecrypt(st, env, aad = '') {
  // Clone-and-commit: unauthenticated/forged envelopes must not mutate live state (Boby flaw 1).
  const work = JSON.parse(JSON.stringify(st));
  const out = await ratchetDecryptInner(work, env, aad);
  for (const k of Object.keys(st)) delete st[k]; Object.assign(st, work);
  return out;
}
async function ratchetDecryptInner(st, env, aad = '') {
  if (env.type !== 'ghost-ratchet' || !env.header || !Number.isInteger(env.header.n) || !Number.isInteger(env.header.pn)
      || env.header.n < 0 || env.header.pn < 0 || env.header.n > 1e9 || env.header.pn > 1e9 || !env.header.dh?.x)
    throw new Error('bad envelope');
  const skipped = await trySkipped(st, env, aad); if (skipped !== null) return skipped;
  if (!samePub(env.header.dh, st.dhr)) { await skipUntil(st, env.header.pn); await dhRatchet(st, env.header); }
  await skipUntil(st, env.header.n);
  const [next, mk] = await kdfCk(new Uint8Array(unb64(st.ckr))); st.ckr = b64(next); st.nr++;
  return dec.decode(await subtle.decrypt({ name: 'AES-GCM', iv: unb64(env.iv),
    additionalData: enc.encode(aad + JSON.stringify(env.header)) }, await msgKey(mk), unb64(env.ct)));
}
export const serializeRatchet = st => JSON.stringify(st);
export const deserializeRatchet = s => JSON.parse(s);
