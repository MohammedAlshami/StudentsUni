#!/usr/bin/env python3
"""Apply official Nottingham Malaysia tuition-fee tables."""
import re, sys, os
from bs4 import BeautifulSoup
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import num, USD_MYR_RATE, RATE_DATE, usd_from_myr
from match import score_strict

PAGES={
 'foundation':('unmc_Foundation-courses.html','https://www.nottingham.edu.my/Study/Foundation-courses/Tuition-fees.aspx','total'),
 'ug':('unmc_Undergraduate-courses.html','https://www.nottingham.edu.my/Study/Undergraduate-courses/Tuition-fees.aspx','annual'),
 'pg':('unmc_Postgraduate-courses.html','https://www.nottingham.edu.my/Study/Postgraduate-courses/Tuition-fees.aspx','total'),
}
rows=[]
for key,(fn,url,basis) in PAGES.items():
    s=BeautifulSoup(open('/tmp/opencode/'+fn,errors='replace').read(),'lxml')
    for t in s.find_all('table'):
        trs=t.find_all('tr')
        if not trs: continue
        head=[c.get_text(' ',strip=True) for c in trs[0].find_all(['th','td'])]
        pi=next((i for i,h in enumerate(head) if re.search(r'programme',h,re.I)),None)
        fi=next((i for i,h in enumerate(head) if re.search(r'international',h,re.I)),None)
        if pi is None or fi is None:
            if len(head)==3 and re.search(r'programme',head[0],re.I): pi,fi=0,2
            else: continue
        qi=next((i for i,h in enumerate(head) if re.search(r'qualification',h,re.I)),None)
        for tr in trs[1:]:
            c=[x.get_text(' ',strip=True) for x in tr.find_all(['td','th'])]
            if pi>=len(c) or fi>=len(c): continue
            v=num(c[fi])
            if not v: continue
            name=c[pi]
            if qi is not None and qi<len(c) and c[qi] and c[qi].lower() not in name.lower():
                name=f"{c[qi]} {name}"
            rows.append({"program":name,"fee_myr":v,"basis":basis,"url":url})
print('unmc rows',len(rows))
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
applied=0
for o in db.offerings.find({"_id":re.compile("^unmc/")}):
    d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
    n=d.get("program_name")
    if not n or (d.get("fees") or {}).get("total") is not None: continue
    cand=[r for r in rows if score_strict(n,r["program"])>=0.8]
    if not cand and "foundation" in n.lower():
        cand=[r for r in rows if "foundation" in r["program"].lower()]
    if not cand: continue
    r=min(cand,key=lambda x:x["fee_myr"])
    m=re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:year|yr)',d.get("duration") or '',re.I)
    yrs=float(m.group(1)) if m else 1
    total_myr=r["fee_myr"]*(yrs if r["basis"]=="annual" else 1)
    fees={"currency":"USD","total":round(usd_from_myr(total_myr),2),
          "per_year":usd_from_myr(r["fee_myr"]) if r["basis"]=="annual" else None,
          "audience":"international","verified":False,"estimated":True,
          "rate":USD_MYR_RATE,"rate_date":RATE_DATE,
          "original":{"currency":"MYR","amount":r["fee_myr"],"basis":r["basis"],"audience":"international",
                      "source_url":r["url"],"source":"official_fee_table"},
          "notes":f"University of Nottingham Malaysia official tuition-fee table: RM {r['fee_myr']:,.0f} {r['basis']} ({r['url']})."}
    db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
    applied+=1
    print(' ',n[:60],r['fee_myr'],r['basis'])
print('unmc applied',applied)
