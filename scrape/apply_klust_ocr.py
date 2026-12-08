#!/usr/bin/env python3
"""Apply the OCR'd KLUST 2026 admission fee table."""
import re, sys, os
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr

URL="https://klust.edu.my/pdf/klust-admission-2026.pdf"
raw=open('/tmp/opencode/klust_ocr.txt',encoding='utf-8',errors='replace').read()
norm=re.sub(r'[^a-z0-9]','',raw.lower())
# Keep a map from normalised index back to raw index for RM search.
idx_map=[]
for i,ch in enumerate(raw):
    if re.match(r'[A-Za-z0-9]',ch): idx_map.append(i)
def norm_name(s): return re.sub(r'[^a-z0-9]','',(s or '').lower())

db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
applied=0
for o in db.offerings.find({"_id":re.compile("^klust/")}):
    d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
    n=d.get("program_name")
    if not n or (d.get("fees") or {}).get("total") is not None: continue
    key=norm_name(n)
    if len(key)<8: continue
    pos=norm.find(key)
    if pos<0:
        # try without "(hons)" / trailing words
        key2=norm_name(re.sub(r'\(.*?\)','',n))
        pos=norm.find(key2) if len(key2)>=8 else -1
    if pos<0: continue
    start=idx_map[pos] if pos < len(idx_map) else 0
    window=raw[start:start+400]
    m=re.search(r'RM\s*([0-9][0-9,]*)',window)
    if not m:
        continue
    amt=float(m.group(1).replace(',',''))
    if amt < 5000: continue
    fees={"currency":"USD","total":round(usd_from_myr(amt),2),"per_year":None,
          "audience":"local","verified":False,"estimated":True,
          "rate":USD_MYR_RATE,"rate_date":RATE_DATE,
          "original":{"currency":"MYR","amount":amt,"basis":"total","audience":"local",
                      "source_url":URL,"source":"official_pdf_ocr"},
          "notes":f"KLUST 2026 admission PDF (OCR): tuition RM {amt:,.0f} ({URL}). Converted at {USD_MYR_RATE}."}
    db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
    applied+=1
    print(f"  {n[:60]:60} RM {amt:,.0f}")
print("klust applied",applied)
