#!/usr/bin/env python3
"""Apply Southern University College 2026 international fee PDF."""
import re, sys, os
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr
from match import score_strict

URL="https://www.southern.edu.my/wp-content/uploads/2025/12/2026-INT-STUDENT-SCHOOL-FEE.REV_.pdf"
rows=[]
for line in open('/tmp/opencode/south.txt',encoding='utf-8',errors='replace'):
    line=line.strip()
    # e.g. "Master of Business Administration 工商管理硕士  1-Year  43,000  7,500  50,500"
    m=re.search(r'^(?P<name>.+?)\s+(?P<dur>[0-9][0-9\.\-]*\s*(?:Years?|Year|Months?)[^0-9]*)\s+(?P<tuition>[0-9][0-9,]*)\s+(?P<other>[0-9][0-9,]*)\s+(?P<total>[0-9][0-9,]*)\s*$', line, re.I)
    if not m: continue
    name=m.group('name')
    name=re.sub(r'[\u4e00-\u9fff（）()]+',' ',name).strip()
    rows.append({"program":name,"total_myr":float(m.group('total').replace(',','')),"duration":m.group('dur').strip()})
print("parsed rows",len(rows))
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
applied=0
for o in db.offerings.find({"_id":re.compile("^southern/")}):
    d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
    n=d.get("program_name")
    if not n or (d.get("fees") or {}).get("total") is not None: continue
    cand=[r for r in rows if score_strict(n,r["program"])>=0.8]
    if not cand: continue
    r=min(cand,key=lambda x:x["total_myr"])
    fees={"currency":"USD","total":round(usd_from_myr(r["total_myr"]),2),"per_year":None,
          "audience":"international","verified":False,"estimated":True,
          "rate":USD_MYR_RATE,"rate_date":RATE_DATE,
          "original":{"currency":"MYR","amount":r["total_myr"],"basis":"total","audience":"international",
                      "source_url":URL,"source":"official_pdf"},
          "notes":f"Southern UC 2026 international programme fee PDF: total RM {r['total_myr']:,.0f} ({URL}). Converted at {USD_MYR_RATE}."}
    db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
    applied+=1
print("southern applied",applied)
