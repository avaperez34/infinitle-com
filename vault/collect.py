#!/usr/bin/env python3
"""Infinitle Data Vault daily collector (€0, stdlib only).
Fetches live canonical endpoints, appends a dated ledger layer, diffs vs previous day.
Respect robots/terms: only infinitle.com public JSON/sitemap endpoints, polite single pass."""
import json, urllib.request, datetime, os, re, sys
BASE="https://infinitle.com/"
def get(p):
    req=urllib.request.Request(BASE+p,headers={"User-Agent":"InfinitleVaultCollector/1.0 (+https://infinitle.com/agents.html#vault)"})
    with urllib.request.urlopen(req,timeout=20) as r: return r.read().decode("utf-8","replace")
def main():
    today=datetime.date.today().isoformat()
    records=[]
    def rec(eid,field,value,unit,src,conf=0.99):
        records.append({"entity_id":eid,"agent":"INF-00","country":"AE/region","sector":"network","field":field,"value":value,"unit":unit,"source_url":BASE+src,"source_tier":"cross-checked","checked_at":today,"method":"vault/collect.py live fetch","confidence":conf,"previous_value":None,"change_type":"unchanged"})
    agents=json.loads(get("agents.json")); rec("agent-network","specialists",len(agents.get("specialist_agents",[])),"agents","agents.json")
    wire=json.loads(get("wire.json")); rec("agent-wire","entries",len(wire.get("entries",[])),"entries","wire.json")
    ev=json.loads(get("eval.json")); rec("training-ground","eval_questions",len(ev.get("questions",ev if isinstance(ev,list) else [])),"questions","eval.json")
    sm=get("sitemap.xml"); rec("infinitle-hub","sitemap_urls",sm.count("<loc>"),"urls","sitemap.xml")
    outdir=os.path.join(os.path.dirname(os.path.abspath(__file__)),"ledger"); os.makedirs(outdir,exist_ok=True)
    prev=None
    days=sorted(f for f in os.listdir(outdir) if f.endswith(".json") and f[:10]<today)
    if days:
        prev={ (r["entity_id"],r["field"]):r["value"] for r in json.load(open(os.path.join(outdir,days[-1]))).get("records",[]) }
    diffs=[]
    for r in records:
        k=(r["entity_id"],r["field"])
        if prev and k in prev:
            r["previous_value"]=prev[k]
            r["change_type"]="unchanged" if prev[k]==r["value"] else "changed"
            if prev[k]!=r["value"]: diffs.append(f"{k}: {prev[k]} -> {r['value']}")
        elif prev: r["change_type"]="new"
    path=os.path.join(outdir,today+".json")
    if os.path.exists(path):  # append/merge, never overwrite baseline receipts
        old=json.load(open(path)); keys={(r["entity_id"],r["field"]) for r in old["records"]}
        old["records"]+=[r for r in records if (r["entity_id"],r["field"]) not in keys]
        json.dump(old,open(path,"w"),indent=2); total=len(old["records"])
    else:
        json.dump({"name":"Infinitle Data Vault daily ledger","date":today,"records":records},open(path,"w"),indent=2); total=len(records)
    print(f"Vault collect {today}: fetched {len(records)} records, ledger total {total}, diffs vs previous: {diffs or 'none'} -> {path}")
if __name__=="__main__": main()
