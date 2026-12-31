// Ghost session layer: wires signed-bundle hybrid handshake + Double Ratchet into the app.
// AAD is identity-bound: ghost-v3|<initiatorFp>><responderFp>|<signed-bundle-hash> on every
// message, plus the ratchet header (ratchet.js appends it). Serializable plain object so the
// app can persist sessions inside its passphrase-encrypted local state. NOT audited.
import { hybridInitiate, hybridRespond, verifyBundle, bundleHash } from './hybrid.js';
import { ratchetInitAlice, ratchetInitBob, ratchetEncrypt, ratchetDecrypt } from './ratchet.js';

export const aadFor = (initiatorFp, responderFp, bHash) => `ghost-v3|${initiatorFp}>${responderFp}|${bHash}`;

export async function initiateSession(myIdentity, contactBundle, opts = {}) {
  await verifyBundle(contactBundle);
  const { sk, hello } = await hybridInitiate(contactBundle, myIdentity, { reset: !!opts.reset });
  const bHash = await bundleHash(contactBundle);
  return { peerFp: contactBundle.fingerprint, role: 'initiator', pq: !!hello.pq,
    aad: aadFor(myIdentity.fingerprint, contactBundle.fingerprint, bHash),
    ratchet: await ratchetInitAlice(sk, contactBundle.dhPub), pendingHello: hello };
}
// opts.seenIds: ids of already-delivered messages. A replayed hello (e.g. glare
// rollback: captured first message resent to replace a live session) is refused
// HERE, before the caller assigns the returned session — assigning first and
// deduping after would let a replay roll the live session back (Boby caveat 2).
// Hello freshness (<=7 days, not future) is enforced in verifyHello.
export async function acceptSession(myIdentity, myPrekeys, env, opts = {}) {
  if (!env?.hello) throw new Error('first ratchet message must carry signed hello');
  if (env.toFp !== myIdentity.fingerprint) throw new Error('envelope not addressed to me');
  if (env.fromFp !== env.hello.fingerprint) throw new Error('envelope/hello sender mismatch');
  const sk = await hybridRespond(myPrekeys, env.hello); // verifies hello + bundle signatures
  const bHash = await bundleHash(myPrekeys.bundle);
  const sess = { peerFp: env.fromFp, role: 'responder', pq: !!env.hello.pq,
    aad: aadFor(env.fromFp, myIdentity.fingerprint, bHash),
    ratchet: ratchetInitBob(sk, myPrekeys.dhPair), pendingHello: null };
  const inner = await decryptSessionMessage(sess, env);
  if (opts.seenIds && [...opts.seenIds].includes(inner.id))
    throw new Error('duplicate message refused (replayed hello; live session unchanged)');
  if (!Number.isFinite(inner.ts) || inner.ts > Date.now() + 5 * 60 * 1000
      || Date.now() - inner.ts > 7 * 24 * 3600 * 1000)
    throw new Error('stale first message refused (possible replay; ask sender to resend)');
  return { sess, inner };
}
export async function encryptSessionMessage(sess, myFp, text, ttl = 0) {
  const inner = JSON.stringify({ text, ts: Date.now(), ttl, id: crypto.randomUUID() });
  const env = await ratchetEncrypt(sess.ratchet, inner, sess.aad);
  const out = { ...env, fromFp: myFp, toFp: sess.peerFp };
  if (sess.pendingHello) { out.hello = sess.pendingHello; sess.pendingHello = null; }
  return out;
}
export async function decryptSessionMessage(sess, env) {
  if (env.fromFp !== sess.peerFp) throw new Error('sender mismatch for session');
  const plain = await ratchetDecrypt(sess.ratchet, env, sess.aad); // AAD + header authenticated
  const inner = JSON.parse(plain);
  if (typeof inner.text !== 'string' || !Number.isFinite(inner.ts) || !Number.isFinite(inner.ttl) || !inner.id)
    throw new Error('bad payload');
  return inner;
}

// Glare: both sides initiated. Lower fingerprint keeps initiator role; higher resets to responder.
export const glareWinner = (myFp, peerFp) => myFp < peerFp ? 'me' : 'peer';
