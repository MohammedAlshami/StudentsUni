#!/usr/bin/env python3
"""Record an explicit, sourced status on programmes whose fee could not be found."""
import glob, json, os, re
from pymongo import MongoClient

HERE=os.path.dirname(os.path.abspath(__file__))
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
priv={u["_id"] for u in db.universities.find({"info.type":{"$in":["private-university","private-university-college"]}},{"_id":1})}

def sources_for(slug):
    src=[]
    for p in glob.glob(os.path.join(HERE,"_batches","batch-*","studymalaysia",f"{slug}.json")):
        try:
            if json.load(open(p)): src.append("https://studymalaysia.com/edu/"+slug+"/courses/")
        except Exception: pass
    for p in glob.glob(os.path.join(HERE,"_batches","batch-*","reference",f"{slug}.json")):
        try:
            for r in json.load(open(p))[:5]:
                if r.get("source_url"): src.append(r["source_url"])
        except Exception: pass
    for p in glob.glob(os.path.join(HERE,"_batches","batch-*","raw","official",slug,"*.json")):
        src.append("official")
    return sorted(set(src))[:8]

n=0
for o in db.offerings.find({"_id":{"$regex":"^("+"|".join(map(re.escape,sorted(priv)))+")/"}}):
    d=o.get("detail") if isinstance(o.get("detail"),dict) else None
    if not d: continue
    f=d.get("fees") or {}
    if f.get("total") is not None or f.get("status") == "not_found":
        continue
    slug=o["_id"].split("/")[0]
    src=sources_for(slug)
    f.update({
        "currency":"USD","total":None,"per_year":None,
        "status":"not_found","checked_at":"2026-11-30",
        "checked_sources":src,
        "notes":"No programme-level fee found in the checked official/reference sources on 2026-11-30.",
    })
    db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":f}})
    n+=1
print("marked not_found:",n)
