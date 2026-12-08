#!/usr/bin/env python3
"""Apply Afterschool.my course-page tuition figures (local, RM total)."""
import re, sys, os
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import get, USD_MYR_RATE, RATE_DATE, usd_from_myr
from match import score_strict

MAP={
 'aimst':[('uni','aimst-university')],'mediu':[('uni','al-madinah-international-university')],
 'help':[('uni','help-university')],'pu':[('uni','perdana-university')],
 'wou':[('uni','wawasan-open-university')],'unmc':[('uni','university-of-nottingham-malaysia-campus')],
 'mahsa':[('uni','mahsa-university')],
 'aeu':[('uni','asia-e-university')],'must':[('uni','malaysia-university-of-science-and-technology')],
 'unirazak':[('uni','universiti-tun-abdul-razak')],
 'msu':[('uni','management-science-university')],
 'saito':[('col','saito-college')],
 'segi':[('uni','segi-university-and-colleges-kuala-lumpur'),('uni','segi-university-and-colleges-subang-jaya'),
          ('uni','segi-university-and-colleges-penang'),('uni','segi-university-and-colleges-sarawak'),
          ('uni','segi-university-and-colleges-kota-damansara')],
}
xml=open('/tmp/opencode/ascourse.xml',encoding='utf-8',errors='replace').read()
urls=re.findall(r'<loc>\s*([^<\s]+)\s*</loc>',xml)

def parse(url):
    html=get(url)
    if not html: return None
    from bs4 import BeautifulSoup
    s=BeautifulSoup(html,'lxml')
    h1=s.find('h1'); name=re.sub(r'\s+',' ',h1.get_text(' ')).strip() if h1 else None
    if not name: return None
    t=re.sub(r'\s+',' ',s.get_text(' '))
    m=re.search(r'RM\s*([0-9][0-9,]*)\s*Tut?ion\s+Fees',t,re.I)
    if not m: m=re.search(r'Tuition\s+Fees?\s*:?\s*RM\s*([0-9][0-9,]*)',t,re.I)
    if not m: return None
    return {"program":name,"fee_myr":float(m.group(1).replace(',','')),"url":url}

db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
total=0
for slug,specs in MAP.items():
    cand=[]
    for kind,aslug in specs:
        cand += [u for u in urls if f"/{kind}/{aslug}/course/" in u]
    rows=[r for r in (parse(u) for u in cand) if r]
    applied=0
    for o in db.offerings.find({"_id":re.compile("^"+re.escape(slug)+"/")}):
        d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
        n=d.get("program_name")
        if not n or (d.get("fees") or {}).get("total") is not None: continue
        matches=[r for r in rows if score_strict(n,r["program"])>=0.8]
        if not matches: continue
        r=min(matches,key=lambda x:x["fee_myr"])
        fees={"currency":"USD","total":round(usd_from_myr(r["fee_myr"]),2),"per_year":None,
              "audience":"local","verified":False,"estimated":True,
              "rate":USD_MYR_RATE,"rate_date":RATE_DATE,
              "original":{"currency":"MYR","amount":r["fee_myr"],"basis":"total","audience":"local",
                          "source_url":r["url"],"source":"afterschool"},
              "notes":f"Afterschool.my course page: tuition RM {r['fee_myr']:,.0f} ({r['url']}). Converted at {USD_MYR_RATE}."}
        db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
        applied+=1
    print(slug,'pages',len(cand),'with fee',len(rows),'applied',applied)
    total+=applied
print('TOTAL',total)
