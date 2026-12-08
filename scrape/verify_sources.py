#!/usr/bin/env python3
"""Re-fetch the source of every reference/official fee and confirm the amount."""
import json, re, sys
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient

UA="curl/8.5.0"
def text_of(url):
    try:
        r=requests.get(url,headers={"User-Agent":UA},timeout=40)
        if r.status_code!=200: return None
        if url.lower().endswith(".pdf"):
            import subprocess,tempfile,os
            with tempfile.NamedTemporaryFile(suffix=".pdf",delete=False) as f: f.write(r.content); p=f.name
            out=subprocess.run(["pdftotext","-layout",p,"-"],capture_output=True,timeout=60).stdout.decode("utf8","replace")
            os.unlink(p); return out
        s=BeautifulSoup(r.text,"lxml")
        for t in s(["script","style"]): t.decompose()
        return re.sub(r"\s+"," ",s.get_text(" ").replace("\xa0"," "))
    except Exception: return None

def variants(v):
    return {f"{v:,.2f}",f"{v:,.0f}",f"{v:.0f}",str(int(v)),f"{int(v):,}"}

db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
checked=passed=0; fails=[]
for o in db.offerings.find({"detail.fees.original.source":{"$in":["official_pdf"]}}):
    pass
# check every fee whose source is reference_* or official_pdf or official_course_page and not yet verified
for o in db.offerings.find({"detail.fees.total":{"$ne":None}}):
    f=o["detail"]["fees"]; orig=f.get("original") or {}
    src=orig.get("source") or ""
    if not (src.startswith("reference_") or src in ("official_pdf","official_course_page")):
        continue
    url=orig.get("source_url")
    if not url: continue
    checked+=1
    t=text_of(url)
    amt=float(orig.get("amount") or 0)
    if t is None or not any(v in t for v in variants(amt)):
        fails.append({"id":o["_id"],"src":src,"url":url,"amount":amt})
    else:
        passed+=1
        db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees.source_checked":True}})
print("checked",checked,"passed",passed,"failed",len(fails))
for x in fails[:10]: print(" FAIL",x["id"],x["src"],x["amount"])
json.dump(fails,open("_batches/batch-20/source-verification-failures.json","w"),indent=1)
