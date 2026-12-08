#!/usr/bin/env python3
"""Fill accreditation.mqa_code from the MQA register (batch-01/register.json)."""
import json,re,sys
from pymongo import MongoClient
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))) if False else None
sys.path.insert(0,'.')
from match import score_strict

reg=json.load(open('_batches/batch-01/register.json'))
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
by={}
for r in reg:
    by.setdefault(r['uni'],[]).append(r)
filled=0
for slug,rows in by.items():
    for o in db.offerings.find({"_id":re.compile("^"+re.escape(slug)+"/")}):
        d=o.get("detail") if isinstance(o.get("detail"),dict) else None
        if not d or not d.get("program_name"): continue
        acc=d.get("accreditation")
        if isinstance(acc,dict) and acc.get("mqa_code"): continue
        best=max(rows,key=lambda r:score_strict(d["program_name"],r["name"]))
        if score_strict(d["program_name"],best["name"])<0.8: continue
        db.offerings.update_one({"_id":o["_id"]},{"$set":{
            "detail.accreditation":{"mqa_code":best["ref"],"awarding_country":"Malaysia",
                                    "accreditation_period":best.get("accred"),"source":best.get("url")}}})
        filled+=1
print("mqa filled",filled)
