#!/usr/bin/env python3
"""Apply Limkokwing's published total-fee table (third party, estimated)."""
import re, sys, os
from bs4 import BeautifulSoup
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import get, num, USD_MYR_RATE, RATE_DATE, usd_from_myr
from match import score_strict

URL="https://globalassistant.info/limkokwing-university-tuition-fees-structure-scholarship-program-list/"
h=get(URL); s=BeautifulSoup(h,'lxml')
rows=[]
for t in s.find_all('table'):
    trs=t.find_all('tr')
    if not trs: continue
    head=[c.get_text(' ',strip=True) for c in trs[0].find_all(['th','td'])]
    if not any(re.search(r'total fee',x,re.I) for x in head): continue
    ti=next(i for i,x in enumerate(head) if re.search(r'total fee',x,re.I))
    for tr in trs[1:]:
        cells=[c.get_text(' ',strip=True) for c in tr.find_all(['td','th'])]
        if len(cells)<=ti: continue
        v=num(cells[ti])
        if not v: continue
        rows.append({"program":cells[0],"total_myr":v,"duration":cells[1] if len(cells)>2 else None})
print("rows",len(rows))
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
applied=0
for o in db.offerings.find({"_id":re.compile("^luct/")}):
    d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
    n=d.get("program_name")
    if not n or (d.get("fees") or {}).get("total") is not None: continue
    cand=[r for r in rows if score_strict(n,r["program"])>=0.8]
    if not cand: continue
    r=min(cand,key=lambda x:x["total_myr"])
    usd=usd_from_myr(r["total_myr"])
    fees={"currency":"USD","total":round(usd,2),"per_year":None,"audience":"international",
          "verified":False,"estimated":True,"rate":USD_MYR_RATE,"rate_date":RATE_DATE,
          "original":{"currency":"MYR","amount":r["total_myr"],"basis":"total","audience":"international",
                      "source_url":URL,"source":"thirdparty_table"},
          "notes":f"Published Limkokwing fee table: total RM {r['total_myr']:,.0f} ({URL}). Converted at {USD_MYR_RATE} ({RATE_DATE})."}
    db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
    applied+=1
print("luct applied",applied)
