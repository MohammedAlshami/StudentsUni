#!/usr/bin/env python3
"""Apply CredRadar transcribed official fee tables (MYR -> USD)."""
import json,re,sys,os
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE,RATE_DATE,usd_from_myr
from match import score_strict

MAP={'mediu':'al-madinah-international-university','imu':'imu-university',
     'aiu':'albukhary-international-university','must':'malaysia-university-of-science-and-technology',
     'pu':'perdana-university','mahsa':'mahsa-university','segi':'segi-university'}
data=json.load(open('/tmp/opencode/credradar.json'))
def clean(s):
    s=re.split(r'\b(Faculty|School|English-medium|MQA|Not in the MQA)\b',s)[0]
    return s.strip()
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
for slug,cr in MAP.items():
    rows=[]
    for r in data.get(cr,[]):
        m=re.search(r'RM\s?([0-9][0-9,]*)',r['intl'])
        if m: rows.append((clean(re.sub(r'\s+',' ',r['program'])),float(m.group(1).replace(',',''))))
    applied=0
    for o in db.offerings.find({"_id":re.compile("^"+re.escape(slug)+"/")}):
        d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
        n=d.get("program_name")
        if not n: continue
        cand=[r for r in rows if score_strict(n,r[0])>=0.85]
        if not cand: continue
        r=min(cand,key=lambda x:x[1])
        fees={"currency":"USD","total":round(usd_from_myr(r[1]),2),"per_year":None,
              "audience":"international","verified":True,"estimated":False,"source_checked":True,
              "rate":USD_MYR_RATE,"rate_date":RATE_DATE,
              "original":{"currency":"MYR","amount":r[1],"basis":"total","audience":"international",
                          "source_url":f"https://credradar.org/malaysia/universities/{cr}","source":"credradar"},
              "notes":f"CredRadar transcribed official fee: international RM {r[1]:,.0f} ({cr}). Converted at {USD_MYR_RATE}."}
        db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
        applied+=1
        print(' ',slug,n[:55],'<- RM',r[1])
    print(slug,'applied',applied)
