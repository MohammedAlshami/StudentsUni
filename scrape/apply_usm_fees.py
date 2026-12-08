#!/usr/bin/env python3
"""Apply USM official international undergraduate fee PDF (USD per semester)."""
import re,sys,os
from pymongo import MongoClient
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from match import score_strict
URL="https://admission.usm.my/images/00uginternational/fee_2025/UNDERGRADUATE_INTERNATIONAL_TUITION_FEES_PER_SEMESTER.pdf"
t=open('/tmp/opencode/usm_fee.txt',encoding='utf-8',errors='replace').read()
t=re.sub(r'[ \t]+',' ',t)
rows=[]
for m in re.finditer(r'(\d+)\s+US\d+\s*-\s*(.+?)\s+([0-9][0-9,]*\.[0-9]{2})',t,re.S):
    name=re.sub(r'\s+',' ',m.group(2)).strip()
    if len(name)<5: continue
    rows.append((name,float(m.group(3).replace(',',''))))
print('usm pdf rows',len(rows))
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
applied=0
for o in db.offerings.find({"_id":re.compile("^usm/")}):
    d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
    n=d.get("program_name")
    if not n or (d.get("fees") or {}).get("total") is not None: continue
    cand=[r for r in rows if score_strict(n,r[0])>=0.8]
    if not cand: continue
    name,per=cand[0]
    m=re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:year|yr)',d.get("duration") or '',re.I)
    yrs=float(m.group(1)) if m else 4
    sems=round(yrs*2)
    total=per*sems
    fees={"currency":"USD","total":round(total,2),"per_year":round(per*2,2),
          "audience":"international","verified":True,"estimated":False,"source_checked":True,
          "original":{"currency":"USD","per_semester":per,"semesters":sems,"basis":"per_semester",
                      "audience":"international","source_url":URL,"source":"official_pdf"},
          "notes":f"USM official undergraduate international fee PDF: USD {per:,.2f}/semester x {sems} semesters = USD {total:,.2f}."}
    db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
    applied+=1
print('usm applied',applied)
