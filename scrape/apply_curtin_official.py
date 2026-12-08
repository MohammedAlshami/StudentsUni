#!/usr/bin/env python3
"""Apply Curtin Malaysia's official course-fee table (annual, international)."""
import re, sys, os
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr

URL="https://curtin.edu.my/study/fee/course-fees/"
RULES=[
 (r"^Foundation",29700),
 (r"^Diploma of Commerce|^Diploma of Media|^Diploma of Information Technology|^Diploma in Aquaculture",29500),
 (r"^Bachelor of Engineering",51100),
 (r"^Bachelor of (Commerce|Business Administration)",38200),
 (r"^Bachelor of Computing",48100),
 (r"^Bachelor of Technology",38600),
 (r"^Bachelor of Communications",39100),
 (r"Psychological Science",43500),
 (r"Health, Safety and Environment",43500),
 (r"Construction Management",48200),
 (r"Applied Geology",51100),
]
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
applied=0
for o in db.offerings.find({"_id":re.compile("^curtin/")}):
    d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
    n=d.get("program_name")
    if not n or (d.get("fees") or {}).get("total") is not None: continue
    annual=next((v for pat,v in RULES if re.search(pat,n,re.I)),None)
    if annual is None: continue
    m=re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(?:year|yr)",d.get("duration") or "",re.I)
    yrs=float(m.group(1)) if m else 1
    usd=usd_from_myr(annual*yrs)
    fees={"currency":"USD","total":round(usd,2),"per_year":usd_from_myr(annual),
          "audience":"international","verified":False,"estimated":True,
          "rate":USD_MYR_RATE,"rate_date":RATE_DATE,
          "original":{"currency":"MYR","per_year":annual,"basis":"annual","audience":"international",
                      "source_url":URL,"source":"official_fee_table"},
          "notes":f"Curtin Malaysia official course-fee table: international RM {annual:,}/year; total = RM {annual*yrs:,.0f} over {yrs} years ({URL})."}
    db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
    applied+=1
print("curtin official table applied",applied)
