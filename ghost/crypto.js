// Ghost E2E crypto — proven primitives only (WebCrypto): X25519 (fallback P-256) + HKDF-SHA256 + AES-256-GCM.
// No home-grown cipher. Double Ratchet in ratchet.js, ML-KEM hybrid in hybrid.js. NOT audited — audit later.
const subtle = globalThis.crypto.subtle;
const enc = new TextEncoder(), dec = new TextDecoder();
export const b64 = buf => { const u=new Uint8Array(buf); let o=''; for(let i=0;i<u.length;i+=32768) o+=String.fromCharCode(...u.subarray(i,i+32768)); return btoa(o); };
export const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;

export async function generateIdentity() {
  let kp;
  try { kp = await subtle.generateKey({ name: 'X25519' }, true, ['deriveBits']); }
  catch { kp = await subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']); }
  const pub = await subtle.exportKey('jwk', kp.publicKey);
  const priv = await subtle.exportKey('jwk', kp.privateKey);
  const publicJwk = pub.crv === 'X25519' ? { kty: pub.kty, crv: pub.crv, x: pub.x }
    : { kty: pub.kty, crv: pub.crv, x: pub.x, y: pub.y };
  const sign = await generateSigningKeys();
  return { publicJwk, privateJwk: priv, fingerprint: await fingerprint(publicJwk, sign.signPubJwk), ...sign };
}
export async function fingerprint(pubJwk, signPubJwk) {
  if (!signPubJwk) throw new Error('fingerprint requires signing key (identity binding)');
  const h = await subtle.digest('SHA-256', enc.encode(pubJwk.crv + '.' + pubJwk.x + '.' + (pubJwk.y || '') + '|' + signPubJwk.crv + '.' + signPubJwk.x + '.' + (signPubJwk.y || '')));
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('').match(/.{4}/g).join(' ');
}
const algOf = jwk => jwk.crv === 'X25519' ? { name: 'X25519' } : { name: 'ECDH', namedCurve: 'P-256' };
const impPub = jwk => subtle.importKey('jwk', { ...jwk, key_ops: [] }, algOf(jwk), true, []);
const impPriv = jwk => subtle.importKey('jwk', jwk, algOf(jwk), true, ['deriveBits']);

async function sharedKey(myPrivJwk, theirPubJwk, info) {
  if (myPrivJwk.crv !== theirPubJwk.crv) throw new Error('curve mismatch');
  const bits = await subtle.deriveBits({ ...algOf(theirPubJwk), public: await impPub(theirPubJwk) }, await impPriv(myPrivJwk), 256);
  const hk = await subtle.importKey('raw', bits, 'HKDF', false, ['deriveKey']);
  return subtle.deriveKey({ name: 'HKDF', hash: 'SHA-256', salt: enc.encode('ghost-v1'), info: enc.encode(info) },
    hk, { name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']);
}
async function aesEncrypt(key, plaintext, aad) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = await subtle.encrypt({ name: 'AES-GCM', iv, additionalData: enc.encode(aad) }, key, enc.encode(plaintext));
  return { iv: b64(iv), ct: b64(ct) };
}
async function aesDecrypt(key, { iv, ct }, aad) {
  const pt = await subtle.decrypt({ name: 'AES-GCM', iv: unb64(iv), additionalData: enc.encode(aad) }, key, unb64(ct));
  return dec.decode(pt);
}
// 1-to-1 envelope: transport-agnostic ciphertext (paste, QR, future relay server sees only this).
export async function encryptFor(myId, theirPubJwk, text, meta = {}) {
  const key = await sharedKey(myId.privateJwk, theirPubJwk, 'ghost-1to1');
  const aad = myId.fingerprint + '>' + (meta.theirFp || await fingerprint(theirPubJwk, meta.theirSignPub));
  const inner = JSON.stringify({ text, ts: Date.now(), ttl: meta.ttl || 0, id: crypto.randomUUID() });
  return { v: 1, type: 'ghost-msg', from: myId.publicJwk, fromSignPub: myId.signPubJwk, fromFp: myId.fingerprint, ...(await aesEncrypt(key, inner, aad)) };
}
export async function decryptFrom(myId, env) {
  if (env.type !== 'ghost-msg' || await fingerprint(env.from, env.fromSignPub) !== env.fromFp) throw new Error('sender fingerprint mismatch');
  const key = await sharedKey(myId.privateJwk, env.from, 'ghost-1to1');
  const aad = env.fromFp + '>' + myId.fingerprint;
  const inner = JSON.parse(await aesDecrypt(key, env, aad));
  if (typeof inner.text !== 'string' || !Number.isFinite(inner.ts) || !Number.isFinite(inner.ttl)) throw new Error('bad payload');
  return inner; // {text, ts, ttl, id} — all GCM-authenticated
}
// Groups: random AES-256 group key, wrapped per-member via ECDH.
export async function createGroup(myId, memberPubJwks) {
  const gk = await subtle.generateKey({ name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']);
  const raw = b64(await subtle.exportKey('raw', gk));
  const wraps = {};
  for (const pub of memberPubJwks) {
    const k = await sharedKey(myId.privateJwk, pub.publicJwk || pub, 'ghost-group-wrap');
    wraps[pub.fingerprint || await fingerprint(pub.publicJwk || pub, pub.signPubJwk)] = await aesEncrypt(k, raw, 'wrap');
  }
  return { groupKeyB64: raw, wraps };
}
export const importGroupKey = rawB64 => subtle.importKey('raw', unb64(rawB64), { name: 'AES-GCM' }, true, ['encrypt', 'decrypt']);
export async function unwrapGroupKey(myId, senderPubJwk, wrap) {
  const k = await sharedKey(myId.privateJwk, senderPubJwk, 'ghost-group-wrap');
  return aesDecrypt(k, wrap, 'wrap');
}
export async function encryptGroup(groupKeyB64, text, groupId) {
  return { v: 1, type: 'ghost-group-msg', groupId, ts: Date.now(), ...(await aesEncrypt(await importGroupKey(groupKeyB64), text, groupId)) };
}
export async function decryptGroup(groupKeyB64, env) {
  return aesDecrypt(await importGroupKey(groupKeyB64), env, env.groupId);
}
// Passphrase backup (PBKDF2 310k + AES-GCM) for identity + data export.
async function passKey(pass, salt) {
  const base = await subtle.importKey('raw', enc.encode(pass), 'PBKDF2', false, ['deriveKey']);
  return subtle.deriveKey({ name: 'PBKDF2', salt, iterations: 600000, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
export async function encryptBackup(pass, obj) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const box = await aesEncrypt(await passKey(pass, salt), JSON.stringify(obj), 'ghost-backup');
  return { v: 1, type: 'ghost-backup', salt: b64(salt), ...box };
}
export async function decryptBackup(pass, box) {
  return JSON.parse(await aesDecrypt(await passKey(pass, new Uint8Array(unb64(box.salt))), box, 'ghost-backup'));
}
export const isExpired = (msg, now = Date.now()) => msg.ttl > 0 && now > msg.ts + msg.ttl * 1000;
export const purgeExpired = (msgs, now = Date.now()) => msgs.filter(m => !isExpired(m, now));

// Signing identity (Ed25519 preferred, ECDSA P-256 fallback) — binds prekey bundles/hellos to identity.
const signAlg = jwk => jwk.crv === 'Ed25519' ? { name: 'Ed25519' } : { name: 'ECDSA', namedCurve: 'P-256' };
const signParams = jwk => jwk.crv === 'Ed25519' ? { name: 'Ed25519' } : { name: 'ECDSA', hash: 'SHA-256' };
const pickSign = j => j.crv === 'Ed25519' ? { kty: j.kty, crv: j.crv, x: j.x } : { kty: j.kty, crv: j.crv, x: j.x, y: j.y };
export async function generateSigningKeys() {
  let kp;
  try { kp = await subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']); }
  catch { kp = await subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']); }
  return { signPubJwk: pickSign(await subtle.exportKey('jwk', kp.publicKey)),
           signPrivJwk: await subtle.exportKey('jwk', kp.privateKey) };
}
export async function ensureSigningKeys(identity) {
  if (!identity.signPubJwk || !identity.signPrivJwk) { Object.assign(identity, await generateSigningKeys()); identity.fingerprint = await fingerprint(identity.publicJwk, identity.signPubJwk); }
  return identity;
}
export async function signData(identity, text) {
  await ensureSigningKeys(identity);
  const key = await subtle.importKey('jwk', identity.signPrivJwk, signAlg(identity.signPubJwk), false, ['sign']);
  return b64(await subtle.sign(signParams(identity.signPubJwk), key, enc.encode(text)));
}
export async function verifyData(signPubJwk, text, sigB64) {
  try {
    const key = await subtle.importKey('jwk', { ...signPubJwk, key_ops: ['verify'] }, signAlg(signPubJwk), false, ['verify']);
    return await subtle.verify(signParams(signPubJwk), key, unb64(sigB64), enc.encode(text));
  } catch { return false; }
}
// Deterministic JSON for signing/transcripts.
export const canonical = o => o === null || typeof o !== 'object' ? JSON.stringify(o)
  : Array.isArray(o) ? '[' + o.map(canonical).join(',') + ']'
  : '{' + Object.keys(o).sort().map(k => JSON.stringify(k) + ':' + canonical(o[k])).join(',') + '}';
export async function sha256Hex(text) {
  const h = await subtle.digest('SHA-256', enc.encode(text));
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('');
}
