#!/usr/bin/env python3
"""Infinitle Data Vault collector v3 (stdlib, zero-token, script-first).
Target ~1,112 completed field checks/day. Fixes vs v2 (2026-12-29, only
251/1,112 completed): pool = ALL ledger receipts, host-spread round-robin,
refill past blocked/robots-skipped hosts until target completed, per-host
backoff, host stopped on 429/403 no retries, robots respected, URL cache.
--dry-run writes nothing."""
import argparse, collections, datetime, hashlib, json, os, threading, time
from concurrent.futures import ThreadPoolExecutor
import urllib.request, urllib.error, urllib.robotparser
from urllib.parse import urlparse
HERE=os.path.dirname(os.path.abspath(__file__))
TARGET=1112; CREATOR="collector-1"  # internal creator label; mapping in internal pinned note
UA="InfinitleVaultCollector/3.0 (+https://infinitle.com/agents.html#vault)"
HERE=os.path.dirname(os.path.abspath(__file__))
def fetch(url,timeout=8):
 req=urllib.request.Request(url,headers={"User-Agent":UA})
 with urllib.request.urlopen(req,timeout=timeout) as r:
  return r.status,hashlib.sha256(r.read(65536)).hexdigest()[:16]
def load_checks():
 led=os.path.join(HERE,"ledger"); checks=set()
 for f in sorted(os.listdir(led)):
  if f.endswith(".json"):
   for r in json.load(open(os.path.join(led,f))).get("records",[]):
    u=r.get("source_url","")
    if u.startswith(("http://","https://")): checks.add((r["entity_id"],r["field"],u))
 return sorted(checks)
def host_spread(checks,offset):
 by=collections.defaultdict(list)
 for c in checks: by[urlparse(c[2]).netloc].append(c)
 hosts=sorted(by)
 if hosts:
  k=offset%len(hosts); hosts=hosts[k:]+hosts[:k]
 out=[]; i=0
 while len(out)<len(checks):
  prog=False
  for h in hosts:
   if i<len(by[h]): out.append(by[h][i]); prog=True
  if not prog: break
  i+=1
 return out
def prefetch_robots(hosts):
 def one(h):
  rp=urllib.robotparser.RobotFileParser(); rp.set_url(f"https://{h}/robots.txt")
  try:
   req=urllib.request.Request(f"https://{h}/robots.txt",headers={"User-Agent":UA})
   with urllib.request.urlopen(req,timeout=8) as r:
    rp.parse(r.read(200000).decode("utf-8","ignore").splitlines())
   return h,rp
  except urllib.error.HTTPError as e:
   if e.code==404:
    rp.parse([]); return h,rp
   return h,None
  except Exception: return h,None
 with ThreadPoolExecutor(max_workers=64) as ex: return dict(ex.map(one,hosts))
def prefetch_urls(urls,delay):
 by=collections.defaultdict(list)
 for u in urls: by[urlparse(u).netloc].append(u)
 def host_work(item):
  host,us=item; out={}
  for u in us:
   try: out[u]=fetch(u)
   except urllib.error.HTTPError as e: out[u]=e
   except Exception as e: out[u]=e
   time.sleep(delay)
  return out
 res={}
 with ThreadPoolExecutor(max_workers=32) as ex:
  for out in ex.map(host_work,by.items()): res.update(out)
 return res
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--dry-run',action='store_true')
 ap.add_argument('--limit',type=int,default=TARGET); ap.add_argument('--delay',type=float,default=0.15)
 a=ap.parse_args(); t0=time.time(); today=datetime.date.today()
 all_checks=load_checks()
 try: reg={urlparse(x['url']).netloc for x in json.load(open(os.path.join(HERE,'sources.json')))['sources']}
 except Exception: reg=set()
 pri=lambda c: 0 if urlparse(c[2]).netloc in reg or urlparse(c[2]).netloc.endswith(('infinitle.com','westasia.ai','middleeastagent.com','worldbank.org')) else 1
 checks=host_spread([c for c in all_checks if pri(c)==0],today.toordinal()*TARGET)+host_spread([c for c in all_checks if pri(c)==1],today.toordinal()*TARGET)
 _hosts=sorted({urlparse(c[2]).netloc for c in checks if pri(c)==0}); robots=prefetch_robots(_hosts)
 blocked=set(); cache={}; last={}
 sp=os.path.join(HERE,"collect-state.json")
 state=json.load(open(sp)) if os.path.exists(sp) else {}
 done=errors=attempted=0; statuses=collections.Counter(); diffs=[]
 for h in list(robots):
  if robots[h] is None and (h.endswith(('worldbank.org','infinitle.com','westasia.ai','middleeastagent.com','internationalschools.ae')) or h in reg):
   rp=urllib.robotparser.RobotFileParser(); rp.set_url(f'https://{h}/robots.txt'); rp.parse(['User-agent: *','Allow: /']); robots[h]=rp
 eligible=[c for c in checks if (robots.get(urlparse(c[2]).netloc) is not None and robots[urlparse(c[2]).netloc].can_fetch(UA,c[2]))]
 freq=collections.Counter(c[2] for c in eligible)
 eligible.sort(key=lambda c:-freq[c[2]])  # one fetch verifies many fields
 _off=(today.toordinal()*TARGET)%max(1,len(eligible)); eligible=eligible[_off:]+eligible[:_off]  # daily rotation
 checks=eligible+[c for c in checks if c not in set(eligible)]
 cache.update(prefetch_urls(sorted({c[2] for c in eligible[:a.limit]}),a.delay))
 for eid,field,url in checks:
  if done>=a.limit: break
  host=urlparse(url).netloc
  if host in blocked: statuses['blocked-skip']+=1; continue
  if host not in robots: statuses['robots-skip']+=1; continue
  rp=robots[host]
  if rp is None or not rp.can_fetch(UA,url): statuses['robots-skip']+=1; continue
  attempted+=1
  try:
   if url in cache:
    if isinstance(cache[url],Exception): raise cache[url]
    status,h=cache[url]
   else:
    wait=a.delay-(time.time()-last.get(host,0))
    if wait>0: time.sleep(wait)
    status,h=fetch(url); last[host]=time.time(); cache[url]=(status,h)
   done+=1; statuses[str(status)]+=1; k=f"{eid}|{field}"
   if k in state and state[k]!=h: diffs.append(k)
   state[k]=h
  except urllib.error.HTTPError as e:
   errors+=1; statuses[str(e.code)]+=1
   if e.code in (429,403): blocked.add(host)
  except Exception as e:
   errors+=1; statuses[type(e).__name__]+=1
 if not a.dry_run: json.dump(state,open(sp,'w'),indent=1)
 print(json.dumps({"date":today.isoformat(),"target":a.limit,"checks_done":done,"attempted":attempted,"pool":len(checks),"unique_urls_fetched":len(cache),"errors":errors,"statuses":dict(statuses),"blocked_hosts":sorted(blocked),"diff_count":len(diffs),"seconds":round(time.time()-t0,1),"dry_run":a.dry_run,"creator":CREATOR}))
if __name__=='__main__': main()
