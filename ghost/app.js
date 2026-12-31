import * as G from './crypto.js';
import * as R from './relay-client.js';
import { generatePrekeyBundle, verifyBundle } from './hybrid.js';
import { initiateSession, acceptSession, encryptSessionMessage, decryptSessionMessage, glareWinner } from './session.js';
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let state=null,pass='',selected=null;
const MIN_PASSPHRASE=12; // new identities only; existing passphrases still unlock
const seenIds=()=>[...(state.seenIds||[]),...state.messages.map(m=>m.id)];
const rememberId=id=>{if(!id)return;state.seenIds||=[];if(!state.seenIds.includes(id)){state.seenIds.push(id);if(state.seenIds.length>1000)state.seenIds=state.seenIds.slice(-1000);}};
const bc='BroadcastChannel' in window?new BroadcastChannel('ghost-relay'):null;
async function save(){localStorage.ghost=JSON.stringify(await G.encryptBackup(pass,state));}
async function load(p){state=await G.decryptBackup(p,JSON.parse(localStorage.ghost));pass=p;await ensureKeys();}
async function ensureKeys(){await G.ensureSigningKeys(state.identity);state.sessions||={};if(!state.prekeys||Date.now()>state.prekeys.bundle.expires)state.prekeys=await generatePrekeyBundle(state.identity);}
function render(){
 $('setup').hidden=!!state;$('app').hidden=!state;if(!state)return;
 state.blocked||=[];state.groups||=[];state.messages||=[];state.contacts||=[];state.seenIds||=[];state.pendingResets||={};state.relayTokens||={};
 $('me').textContent=state.name+' · '+state.identity.fingerprint.slice(0,19)+'…';
 const q=($('search')?.value||'').toLowerCase();
 $('contacts').innerHTML=state.contacts.map((c,i)=>({c,i})).filter(({c})=>c.name.toLowerCase().includes(q)).map(({c,i})=>`<li><div class="avatar">${esc((c.name||'G')[0].toUpperCase())}</div><div><b>${esc(c.name)}</b><div class="sub">${esc(String(c.fingerprint).slice(0,19))}…</div></div><button data-i="${i}">Chat</button></li>`).join('');
 document.querySelectorAll('#contacts button').forEach(b=>b.onclick=()=>{selected=state.contacts[+b.dataset.i];render();});
 $('chatWith').textContent=selected?selected.name:'Select a chat';
 const _sess=selected&&state.sessions?.[selected.fingerprint];
 $('chatSub').textContent=!selected?'End-to-end encrypted':_sess?('Ratchet session · '+(_sess.pq?'ML-KEM hybrid':'classical only')):selected.bundle?'Signed bundle ready · ratchet on first message':'Legacy contact · no forward secrecy';
 $('chatAvatar').textContent=(selected?.name||'G')[0].toUpperCase();
 const before=state.messages.length;state.messages=G.purgeExpired(state.messages);if(state.messages.length!==before)save();
 $('msgs').innerHTML=state.messages.filter(m=>!selected||m.peer===selected.fingerprint).map(m=>`<div class="msg ${esc(m.dir==='out'?'out':'in')}">${esc(m.text)}<small>${new Date(m.ts).toLocaleTimeString()}${m.ttl?' · '+m.ttl+'s':''}</small></div>`).join('')||'<div class="empty"><img src="logo.svg" alt=""><p>Messages disappear, keys stay on your device.</p></div>';
 $('groups').innerHTML=state.groups.map(g=>`<li>${esc(g.name)} (${g.members.length+1} members)</li>`).join('');
 if(state.relayUrl&&!$('relayUrl').value)$('relayUrl').value=state.relayUrl;
}
setInterval(()=>{if(state)render();},5000);
async function receiveEnvelope(env){
 if(state.blocked?.includes(env.fromFp))return;
 if(env.type==='ghost-ratchet'){
   await ensureKeys();let inner,sess=state.sessions[env.fromFp];
   const known=state.contacts.find(c=>c.fingerprint===env.fromFp);
   if(env.hello&&known?.signPubJwk&&JSON.stringify(known.signPubJwk)!==JSON.stringify(env.hello.signPub))throw new Error('pinned signing key changed');
   if(sess&&env.hello&&!env.hello.reset&&sess.role==='initiator'){ // glare: both initiated
     if(glareWinner(state.identity.fingerprint,env.fromFp)==='me'){
       const gid='glare:'+String(env.hello.sig||'').slice(0,32);
       if(seenIds().includes(gid))return; // replayed glare hello: no repeat placeholder
       rememberId(gid);
       state.messages.push({id:gid,peer:env.fromFp,dir:'in',text:'(simultaneous first message resolved — ask them to resend)',ts:Date.now(),ttl:0});await save();render();return;}
     // Peer wins glare: acceptSession enforces hello freshness + seen-id dedup and
     // throws on replay BEFORE we assign, so a captured hello cannot roll back the live session.
     const r=await acceptSession(state.identity,state.prekeys,env,{seenIds:seenIds()});sess=r.sess;inner=r.inner;state.sessions[env.fromFp]=sess;
   }
   else if(env.hello&&(!sess||env.hello.reset)){ // new session, or deliberate signed session-reset replacing either role
     const r=await acceptSession(state.identity,state.prekeys,env,{seenIds:seenIds()});sess=r.sess;inner=r.inner;state.sessions[env.fromFp]=sess;
   }
   else if(sess)inner=await decryptSessionMessage(sess,env);
   else{const r=await acceptSession(state.identity,state.prekeys,env,{seenIds:seenIds()});sess=r.sess;inner=r.inner;state.sessions[env.fromFp]=sess;}
   if(state.messages.some(m=>m.id===inner.id))return;
   rememberId(inner.id);
   if(!state.contacts.find(c=>c.fingerprint===env.fromFp))state.contacts.push({name:'Ghost '+env.fromFp.slice(0,9),publicJwk:env.hello?.from,signPubJwk:env.hello?.signPub,fingerprint:env.fromFp});
   state.messages.push({id:inner.id,peer:env.fromFp,dir:'in',text:inner.text,ts:inner.ts,ttl:inner.ttl});
   await save();render();return;
 }
 const knownLegacy=state.contacts.find(c=>c.fingerprint===env.fromFp);
 if(knownLegacy?.bundle||state.sessions[env.fromFp])throw new Error('legacy downgrade refused for bundle contact');
 const inner=await G.decryptFrom(state.identity,env); // legacy v1, no-bundle contacts only, labelled in UI

 if(state.messages.some(m=>m.id===inner.id)||(state.seenIds||[]).includes(inner.id))return;
 rememberId(inner.id);
 if(!state.contacts.find(c=>c.fingerprint===env.fromFp))state.contacts.push({name:'Ghost '+env.fromFp.slice(0,9),publicJwk:env.from,fingerprint:env.fromFp});
 state.messages.push({id:inner.id,peer:env.fromFp,dir:'in',text:inner.text,ts:inner.ts,ttl:inner.ttl});
 await save();render();
}
if(bc)bc.onmessage=async e=>{try{if(state&&e.data?.to===state.identity.fingerprint)await receiveEnvelope(e.data.envelope);}catch{}};
$('create').onclick=async()=>{
 if(localStorage.ghost){try{await load($('pass').value);render();return;}catch{return alert('Wrong passphrase');}}
 pass=$('pass').value;if(pass.length<MIN_PASSPHRASE)return alert('Passphrase: '+MIN_PASSPHRASE+'+ characters (a short phrase you can remember)');
 state={blocked:[],relayUrl:'',relayTokens:{},seenIds:[],pendingResets:{},name:$('name').value||'Ghost',identity:await G.generateIdentity(),contacts:[],messages:[],groups:[],sessions:{}};await ensureKeys();
 await save();render();
};
$('restore').onclick=async()=>{try{state=await G.decryptBackup($('restorePass').value,JSON.parse($('restoreBox').value));pass=$('restorePass').value;await save();render();}catch{alert('Wrong passphrase or backup');}};
$('shareId').onclick=async()=>{await ensureKeys();await save();await navigator.clipboard.writeText(JSON.stringify({name:state.name,publicJwk:state.identity.publicJwk,signPubJwk:state.identity.signPubJwk,fingerprint:state.identity.fingerprint,bundle:state.prekeys.bundle}));alert('Ghost ID + signed prekey bundle copied. Beta limit: this is ONE reusable prekey (not one-time prekeys), reused for new sessions until it expires in 30 days.');};
$('exportBtn').onclick=async()=>{await navigator.clipboard.writeText(JSON.stringify(await G.encryptBackup(pass,state)));alert('Encrypted backup copied');};
$('lock').onclick=()=>{state=null;selected=null;pass='';render();};
$('addContact').onclick=async()=>{try{const c=JSON.parse($('contactBox').value);const fp=await G.fingerprint(c.publicJwk,c.bundle?.signPub||c.signPubJwk);if(c.fingerprint&&c.fingerprint!==fp)throw 0;if(c.bundle){await verifyBundle(c.bundle);if(c.bundle.fingerprint!==fp)throw 0;}state.contacts.push({name:$('contactName').value||c.name||'Contact',publicJwk:c.publicJwk,signPubJwk:c.bundle?.signPub||c.signPubJwk,fingerprint:fp,bundle:c.bundle||null});await save();render();}catch{alert('Invalid Ghost ID');}};
$('send').onclick=async()=>{if(!selected)return alert('Pick a contact');const text=$('text').value.trim();if(!text)return;const ttl=+$('ttl').value;let env;await ensureKeys();
 if(selected.bundle){let sess=state.sessions[selected.fingerprint];if(!sess){const reset=!!state.pendingResets?.[selected.fingerprint];sess=await initiateSession(state.identity,selected.bundle,{reset});state.sessions[selected.fingerprint]=sess;if(reset)delete state.pendingResets[selected.fingerprint];}env=await encryptSessionMessage(sess,state.identity.fingerprint,text,ttl);}
 else{env=await G.encryptFor(state.identity,selected.publicJwk,text,{ttl,theirFp:selected.fingerprint});alert('Legacy mode: contact has no signed bundle — no forward secrecy. Ask them to re-share Ghost ID.');}
 state.messages.push({id:crypto.randomUUID(),peer:selected.fingerprint,dir:'out',text,ts:Date.now(),ttl});let note='';try{if(state.relayUrl){await R.sendViaRelay(state.relayUrl,selected.fingerprint,env);note=' Delivered via relay.';}}catch(e){note=' Relay failed: '+e.message;}bc?.postMessage({to:selected.fingerprint,envelope:env});await navigator.clipboard.writeText(JSON.stringify(env));$('text').value='';await save();render();alert('Encrypted envelope copied — paste it anywhere.'+note);};
$('receive').onclick=async()=>{try{await receiveEnvelope(JSON.parse($('inbox').value));$('inbox').value='';}catch{alert('Cannot decrypt envelope');}};
$('createGroup').onclick=async()=>{if(!selected)return alert('Pick a contact');const g=await G.createGroup(state.identity,[selected]);state.groups.push({name:$('groupName').value||'Group',members:[selected.fingerprint],groupKeyB64:g.groupKeyB64,wraps:g.wraps});await save();render();alert('Group created, key wrapped for '+selected.name);};
$('relayConnect').onclick=async()=>{try{state.relayUrl=$('relayUrl').value.trim();await R.registerMailbox(state.relayUrl,state);await save();alert('Relay connected');}catch(e){alert(e.message);}};
$('relayPoll').onclick=async()=>{try{const msgs=await R.pollInbox(state.relayUrl||$('relayUrl').value,state);await save();let ok=0,bad=0;for(const m of msgs){try{await receiveEnvelope(m.envelope||m);ok++;}catch{bad++;}}alert(ok+' envelope(s) received'+(bad?', '+bad+' rejected (kept others)':''));}catch(e){alert(e.message);}};
$('pushBtn').onclick=async()=>{try{await R.enablePush(state.relayUrl||$('relayUrl').value,state);await save();alert('Push enabled');}catch(e){alert(e.message);}};
$('blockBtn').onclick=async()=>{if(!selected)return;state.blocked=[...new Set([...(state.blocked||[]),selected.fingerprint])];try{if(state.relayUrl)await R.blockOnRelay(state.relayUrl,state,selected.fingerprint);}catch{}await save();alert('Blocked');};
$('unblockBtn').onclick=async()=>{if(!selected)return;state.blocked=(state.blocked||[]).filter(x=>x!==selected.fingerprint);try{if(state.relayUrl)await R.blockOnRelay(state.relayUrl,state,selected.fingerprint,true);}catch{}await save();alert('Unblocked');};
$('reportBtn').onclick=async()=>{if(!selected)return;const reason=prompt('Report reason (no message content sent)');if(!reason)return;try{if(state.relayUrl)await R.reportOnRelay(state.relayUrl,state,selected.fingerprint,reason);await save();alert('Reported');}catch(e){alert(e.message);}};
$('resetSessionBtn').onclick=async()=>{if(!selected)return alert('Pick a contact first');if(!confirm('Reset / delete the encrypted session with '+selected.name+'? Message history stays on this device. Your next message starts a fresh session; if their messages then fail, ask them to reset too and resend.'))return;state.sessions||={};delete state.sessions[selected.fingerprint];state.pendingResets||={};state.pendingResets[selected.fingerprint]=true;await save();render();alert('Session deleted. Send a message to start a fresh session with '+selected.name+'.');};
$('search')?.addEventListener('input',render);
document.querySelectorAll('.bottomnav button').forEach(n=>n.onclick=()=>{document.querySelectorAll('.bottomnav button').forEach(x=>x.classList.remove('active'));n.classList.add('active');const t=n.dataset.nav;if(t==='chats')document.querySelector('.chats-panel').scrollIntoView({behavior:'smooth'});if(t==='groups'){const g=$('groupsDrawer');g.open=true;g.scrollIntoView({behavior:'smooth'});}if(t==='vault'||t==='settings'){const d=document.querySelector('.drawer.wide');d.open=true;d.scrollIntoView({behavior:'smooth'});}});
if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});
render();
