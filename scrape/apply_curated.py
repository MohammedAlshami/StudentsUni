#!/usr/bin/env python3
"""Apply published programme totals from named sources (AEU, PU) to missing fees."""
import re, sys, os
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr

RULES = {
 "aeu": [
  (r"Foundation in Arts", 30500, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
  (r"Bachelor of Business Administration", 104000, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
  (r"Bachelor of Information.*Communication Technology|BICT", 104000, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
  (r"Master of Business Administration|MBA", 78000, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
  (r"Master.*Management|MSc.*Management|MIM", 55000, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
  (r"PhD.*Business|Doctor.*Business", 62000, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
  (r"PhD.*Education|Doctor.*Education", 62000, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
  (r"Graduate Diploma in Business", 45000, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
  (r"Diploma in Business Studies", 48000, "https://educrestmigration.com/asia-e-university-malaysia-benefits-fees-complete-guide"),
 ],
 "pu": [
  (r"Medicine.*Surgery|MBBS|Doctor of Medicine", 600000, "https://edurank.org/uni/perdana-university"),
  (r"Biomedical Science", 120000, "https://edurank.org/uni/perdana-university"),
  (r"Pharmaceutical Chemistry", 120000, "https://edurank.org/uni/perdana-university"),
  (r"Nursing", 160000, "https://edurank.org/uni/perdana-university"),
  (r"Master of Science in Public Health", 80000, "https://edurank.org/uni/perdana-university"),
  (r"Doctor of Philosophy|PhD", 120000, "https://edurank.org/uni/perdana-university"),
 ],
}
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
for slug,rules in RULES.items():
    applied=0
    for o in db.offerings.find({"_id":re.compile("^"+slug+"/")}):
        d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
        n=d.get("program_name")
        if not n or (d.get("fees") or {}).get("total") is not None: continue
        hit=next((v for pat,v,_ in rules if re.search(pat,n,re.I)),None)
        if hit is None: continue
        url=next(u for pat,v,u in rules if re.search(pat,n,re.I))
        fees={"currency":"USD","total":round(usd_from_myr(hit),2),"per_year":None,
              "audience":"international","verified":False,"estimated":True,
              "rate":USD_MYR_RATE,"rate_date":RATE_DATE,
              "original":{"currency":"MYR","amount":hit,"basis":"total","audience":"international",
                          "source_url":url,"source":"thirdparty_table"},
              "notes":f"Published programme total RM {hit:,} from {url}; converted at {USD_MYR_RATE} ({RATE_DATE})."}
        db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
        applied+=1
    print(slug,"curated applied",applied)
