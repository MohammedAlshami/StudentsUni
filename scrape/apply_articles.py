#!/usr/bin/env python3
"""Apply UniEnrol fee-article rows (international fees) to offerings missing a fee."""
import json, os, re, sys
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import get, parse_unienrol, USD_MYR_RATE, RATE_DATE, usd_from_myr
from match import score_strict

ARTICLES = {
 "imu":"https://articles.unienrol.com/imu-fees-courses/",
 "curtin":"https://articles.unienrol.com/curtin-university-malaysia-fees-courses/",
 "monash":"https://articles.unienrol.com/monash-university-malaysia-fees-courses/",
 "mahsa":"https://articles.unienrol.com/mahsa-university-fees-courses/",
 "fcuc":"https://articles.unienrol.com/first-city-university-college-fees-courses/",
 "uoc":"https://articles.unienrol.com/university-of-cyberjaya-fees-courses/",
 "uniten":"https://articles.unienrol.com/uniten-fees-courses/",
 "utp":"https://articles.unienrol.com/utp-fees-courses/",
 "tarumt":"https://articles.unienrol.com/tarumt-fees-courses/",
 "xmum":"https://articles.unienrol.com/xiamen-university-malaysia-fees-and-courses/",
 "aimst":"https://articles.unienrol.com/aimst-university-fees-courses/",
 "unmc":"https://articles.unienrol.com/university-of-nottingham-malaysia-fees-courses/",
}
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
for slug,url in ARTICLES.items():
    if len(sys.argv)>1 and slug not in sys.argv[1:]: continue
    h=get(url)
    if not h: print(slug,"article fetch failed"); continue
    rows=parse_unienrol(h,url); applied=0
    for o in db.offerings.find({"_id":re.compile("^"+re.escape(slug)+"/")}):
        d=o.get("detail") if isinstance(o.get("detail"),dict) else {}
        name=d.get("program_name")
        if not name: continue
        if (d.get("fees") or {}).get("total") is not None: continue
        cand=[r for r in rows if score_strict(name,r["program"])>=0.8]
        if not cand: continue
        r=min(cand,key=lambda x:(x.get("international_usd") or 1e12, x.get("international_myr") or 1e12))
        if r.get("international_usd"):
            usd=float(r["international_usd"]); cur="USD"; amt=usd; basis="total"
        elif r.get("international_myr"):
            amt=float(r["international_myr"]); usd=usd_from_myr(amt); cur="MYR"; basis="total"
        else: continue
        fees={"currency":"USD","total":round(usd,2),"per_year":None,"audience":"international",
              "verified":False,"estimated":True,"rate":USD_MYR_RATE,"rate_date":RATE_DATE,
              "original":{"currency":cur,"amount":amt,"basis":basis,"audience":"international",
                          "source_url":url,"source":"unienrol_article"},
              "notes":f"Uni Enrol fee article: international fee {amt} {cur} ({url}). Converted at {USD_MYR_RATE} ({RATE_DATE})."}
        db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail.fees":fees,"detail.last_updated":"2026-11-30"}})
        applied+=1
    print(slug,"article rows",len(rows),"applied",applied)
