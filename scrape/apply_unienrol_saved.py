#!/usr/bin/env python3
"""Apply saved UniEnrol course cards to offerings that still have no fee."""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr
from match import score_strict
from pymongo import MongoClient

db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
total=0
for path in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_batches", "batch-20", "unienrol", "*.json"))):
    slug=os.path.basename(path)[:-5]
    rows=json.load(open(path)); applied=0
    for o in db.offerings.find({"_id":re.compile("^"+re.escape(slug)+"/")}):
        d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
        name=d.get("program_name")
        if not name: continue
        if (d.get("fees") or {}).get("total") is not None: continue
        cand=[r for r in rows if score_strict(name,r["program"])>=0.8]
        if not cand: continue
        best=min(cand,key=lambda r:r["fee_myr"])
        m=re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(?:year|yr)",best.get("duration") or "",re.I)
        yrs=float(m.group(1)) if m else None
        py=usd_from_myr(best["fee_myr"]); tot=round(py*yrs,2) if yrs else None
        fees={"currency":"USD","total":tot,"per_year":py,"audience":"local","verified":False,
              "estimated":True,"rate":USD_MYR_RATE,"rate_date":RATE_DATE,
              "original":{"currency":"MYR","per_year":best["fee_myr"],"basis":"annual",
                          "audience":"local","source_url":best["source_url"],"source":"unienrol_site"},
              "notes":(f"Uni Enrol course card: local-student indicative fee from RM {best['fee_myr']:,.0f}/year "
                       f"({best['source_url']}); total = per-year x {yrs or '?'} years. Converted at {USD_MYR_RATE}.")}
        db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
        applied+=1
    print(slug,"applied",applied); total+=applied
print("TOTAL",total)
