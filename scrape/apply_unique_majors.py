#!/usr/bin/env python3
"""Apply reference fee rows whose major is unambiguous for a university.

A row like "Civil Engineering" is attached only when exactly ONE offering of the
same level contains all its distinctive tokens. Ambiguous majors are skipped.
"""
import json, os, re, sys
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from match import distinctive, level_of
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr

db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
for slug in sys.argv[1:]:
    path=f"_batches/batch-20/reference/{slug}.json"
    if not os.path.exists(path): continue
    rows=json.load(open(path))
    offs=[o for o in db.offerings.find({"_id":re.compile("^"+re.escape(slug)+"/")})]
    applied=0
    used=set()
    for r in rows:
        rt=distinctive(r["program"]); rl=level_of(r["program"])
        if not rt: continue
        cands=[]
        for o in offs:
            d=o.get("detail") if isinstance(o.get("detail"),dict) else None
            if not d or not d.get("program_name"): continue
            if (d.get("fees") or {}).get("total") is not None: continue
            if rl and level_of(d["program_name"]) and rl!=level_of(d["program_name"]): continue
            if rt <= distinctive(d["program_name"]):
                cands.append(o)
        if len(cands)!=1: continue
        o=cands[0]
        if o["_id"] in used: continue
        used.add(o["_id"])
        usd=r["value"] if r["currency"]=="USD" else usd_from_myr(r["value"])
        fees={"currency":"USD","total":round(usd,2),"per_year":None,"audience":"international",
              "verified":False,"estimated":True,"rate":USD_MYR_RATE,"rate_date":RATE_DATE,
              "original":{"currency":r["currency"],"amount":r["value"],"basis":r.get("basis","total"),
                          "source_url":r["source_url"],"source":r["source"],"audience":"international"},
              "notes":f"Third-party fee {r['value']} {r['currency']} from {r['source']} ({r['source_url']}); "
                      f"matched by unique major. Converted at {USD_MYR_RATE} ({RATE_DATE})."}
        db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
        applied+=1
    print(slug,"unique-major fees applied",applied)
