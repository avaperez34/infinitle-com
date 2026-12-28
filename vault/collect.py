#!/usr/bin/env python3
"""Infinitle Data Vault collector v2 (stdlib, zero-token, script-first).
Daily rotation targeting 1,112 field checks/day: deterministic slice of ledger
receipts (entity+field+source_url), hash/diff vs previous state, robots.txt
respected per host, polite delay, host stopped on 429/403 block, no retries.
Agent reads only the diff summary this prints. --dry-run writes nothing.
"""
import argparse, socket, collections, datetime, hashlib, json, os, time, urllib.request, urllib.error, urllib.robotparser
from urllib.parse import urlparse
TARGET=1112; UA="InfinitleVaultCollector/2.0 (+https://infinitle.com/agents.html#vault)"
HERE=os.path.dirname(os.path.abspath(__file__))
def fetch(url,timeout=5):
 req=urllib.request.Request(url,headers={"User-Agent":UA})
 with urllib.request.urlopen(req,timeout=timeout) as r:
  body=r.read(65536); return r.status,hashlib.sha256(body).hexdigest()[:16],len(body)
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--dry-run',action='store_true'); ap.add_argument('--limit',type=int,default=TARGET); ap.add_argument('--delay',type=float,default=0.05)
 a=ap.parse_args(); socket.setdefaulttimeout(5); t0=time.time(); today=datetime.date.today()
 led=sorted(f for f in os.listdir(os.path.join(HERE,'ledger')) if f.endswith('.json'))
 records=json.load(open(os.path.join(HERE,'ledger',led[-1]))).get('records',[]) if led else []
 checks=sorted({(r['entity_id'],r['field'],r['source_url']) for r in records if r.get('source_url','').startswith('http')})
 if checks:
  off=(today.toordinal()*TARGET)%len(checks); checks=(checks+checks)[off:off+a.limit]
 robots={}; blocked=set(); done=errors=0; statuses=collections.Counter(); diffs=[]; cache={}
 state_path=os.path.join(HERE,'collect-state.json')
 state=json.load(open(state_path)) if os.path.exists(state_path) else {}
 for eid,field,url in checks:
  host=urlparse(url).netloc
  if host in blocked: continue
  if host not in robots:
   rp=urllib.robotparser.RobotFileParser(); rp.set_url(f"https://{host}/robots.txt")
   try: rp.read(); robots[host]=rp
   except Exception: robots[host]=None  # unreachable robots: skip host politely
  rp=robots[host]
  if rp is None or not rp.can_fetch(UA,url): statuses['robots-skip']+=1; continue
  try:
   if url in cache: status,h=cache[url]  # one fetch verifies many fields of same source
   else:
    status,h,n=fetch(url); cache[url]=(status,h); time.sleep(a.delay)
   done+=1; statuses[str(status)]+=1
   k=f"{eid}|{field}"
   if k in state and state[k]!=h: diffs.append(k)
   state[k]=h
  except urllib.error.HTTPError as e:
   errors+=1; statuses[str(e.code)]+=1
   if e.code in (429,403): blocked.add(host)  # stop source, no retry
  except Exception as e:
   errors+=1; statuses[type(e).__name__]+=1
 if not a.dry_run: json.dump(state,open(state_path,'w'),indent=1)
 print(json.dumps({"date":today.isoformat(),"target":a.limit,"checks_done":done,"unique_urls_fetched":len(cache),"errors":errors,"statuses":dict(statuses),"blocked_hosts":sorted(blocked),"diffs":diffs[:50],"diff_count":len(diffs),"seconds":round(time.time()-t0,1),"dry_run":a.dry_run}))
if __name__=='__main__': main()
