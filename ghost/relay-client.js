// Ghost relay client — relay only ever sees ciphertext envelopes.
// Per-relay mailbox token: each relay gets its OWN token, so one relay operator
// (or a leaked token) cannot authenticate as you on another relay / link mailboxes
// across relays by token. Legacy single token migrates to the first relay used
// after upgrade (preserves its existing mailbox registration), then fresh tokens.
export const relayKey = base => String(base || '').trim().replace(/\/+$/, '').toLowerCase();
export function tokenFor(state, base) {
  state.relayTokens ||= {};
  const key = relayKey(base);
  if (!state.relayTokens[key]) {
    if (state.relayToken && !state.relayTokenMigratedTo) {
      state.relayTokens[key] = state.relayToken;
      state.relayTokenMigratedTo = key;
      delete state.relayToken;
    } else {
      state.relayTokens[key] = [...crypto.getRandomValues(new Uint8Array(32))].map(b => b.toString(16).padStart(2, '0')).join('');
    }
  }
  return state.relayTokens[key];
}
async function call(base, path, opts = {}, token) {
  const r = await fetch(base.replace(/\/$/, '') + path, {
    method: opts.method || 'GET',
    headers: { 'content-type': 'application/json', ...(token ? { 'x-ghost-token': token } : {}) },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || ('relay ' + r.status));
  return j;
}
export async function registerMailbox(base, state) {
  const { signData, ensureSigningKeys } = await import('./crypto.js');
  await ensureSigningKeys(state.identity);
  const fp = state.identity.fingerprint;
  const { nonce } = await call(base, '/v1/challenge?fp=' + encodeURIComponent(fp));
  const sig = await signData(state.identity, `ghost-register|${fp}|${nonce}`);
  return call(base, '/v1/register', { method: 'POST', body: { fp, token: tokenFor(state, base),
    identity: state.identity.publicJwk, signPub: state.identity.signPubJwk, nonce, sig } });
}
export const sendViaRelay = (base, toFp, envelope) => call(base, '/v1/send', { method: 'POST', body: { to: toFp, envelope } });
export const pollInbox = async (base, state) => (await call(base, '/v1/inbox?fp=' + encodeURIComponent(state.identity.fingerprint), {}, tokenFor(state, base))).messages;
export const blockOnRelay = (base, state, targetFp, unblock = false) =>
  call(base, unblock ? '/v1/unblock' : '/v1/block', { method: 'POST', body: { fp: state.identity.fingerprint, target: targetFp } }, tokenFor(state, base));
export const reportOnRelay = (base, state, targetFp, reason) =>
  call(base, '/v1/report', { method: 'POST', body: { fp: state.identity.fingerprint, target: targetFp, reason } }, tokenFor(state, base));

export async function enablePush(base, state) {
  const { key } = await call(base, '/v1/vapid-public-key');
  if (!key) throw new Error('relay has no VAPID key configured');
  const perm = await Notification.requestPermission(); if (perm !== 'granted') throw new Error('notification permission denied');
  const reg = await navigator.serviceWorker.ready;
  const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: Uint8Array.from(atob(key.replace(/-/g,'+').replace(/_/g,'/')), c => c.charCodeAt(0)) });
  return call(base, '/v1/push-subscribe', { method: 'POST', body: { fp: state.identity.fingerprint, subscription: sub.toJSON() } }, tokenFor(state, base));
}
