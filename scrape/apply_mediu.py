#!/usr/bin/env python3
"""Apply Mediu per-programme fee pages archived in Wayback (USD totals)."""
import re, sys, os
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr
from match import score_strict

URLS=[u.strip() for u in open('/tmp/opencode/mediu_fee_urls.txt') if u.strip()]
s=requests.Session(); s.headers['User-Agent']='curl/8.5.0'
rows=[]
for u in URLS:
    try:
        h=s.get('https://web.archive.org/web/2026/'+u,timeout=45).text
    except Exception: continue
    soup=BeautifulSoup(h,'lxml')
    title=soup.title.get_text().strip() if soup.title else ''
    name=re.split(r'\s*[»:]\s*',title)[-1]
    if 'KPT' in name or 'JPS' in name:
        parts=re.split(r'[»:]',title)
        name=parts[1] if len(parts)>1 else title
    name=re.sub(r':.*$','',name).strip()
    usd=myr=None
    for t in soup.find_all('table'):
        for tr in t.find_all('tr'):
            c=[x.get_text(' ',strip=True) for x in tr.find_all(['td','th'])]
            if c and c[0].lower().startswith('full time') and len(c)>=6:
                nums=[x for x in c if re.fullmatch(r'[0-9][0-9,]*',x)]
                if len(nums)>=2:
                    usd=float(nums[-2].replace(',','')); myr=float(nums[-1].replace(',',''))
                    break
        if usd: break
    if usd and name:
        rows.append({"program":name,"usd":usd,"myr":myr,"url":u})
print('mediu fee pages parsed',len(rows))
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
applied=0
for o in db.offerings.find({"_id":re.compile("^mediu/")}):
    d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
    n=d.get("program_name")
    if not n or (d.get("fees") or {}).get("total") is not None: continue
    cand=[r for r in rows if score_strict(n,r["program"])>=0.8]
    if not cand: continue
    r=min(cand,key=lambda x:x["usd"])
    fees={"currency":"USD","total":round(r["usd"],2),"per_year":None,"audience":"international",
          "verified":False,"estimated":True,"rate":USD_MYR_RATE,"rate_date":RATE_DATE,
          "original":{"currency":"USD","amount":r["usd"],"basis":"total","audience":"international",
                      "source_url":r["url"],"source":"official_fee_page"},
          "notes":f"Mediu archived per-programme fee page: Total Fees USD {r['usd']:,.0f} (MYR {r['myr']:,.0f})."}
    db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
    applied+=1
    print(' ',n[:60],r['usd'],r['program'][:50])
print('mediu applied',applied)
