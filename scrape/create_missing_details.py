#!/usr/bin/env python3
"""Create detail records for index-only offerings (no detail file)."""
import re
from pymongo import MongoClient

db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
priv={u["_id"]:u for u in db.universities.find({"info.type":{"$in":["private-university","private-university-college"]}})}
n=0
for slug,u in priv.items():
    idx={}
    for lv in u.get("levels") or []:
        index=lv.get("index")
        progs=index if isinstance(index,list) else ((index or {}).get("programs") or [])
        for e in progs:
            if isinstance(e,dict) and e.get("slug"): idx[e["slug"]]=e
    for o in db.offerings.find({"_id":re.compile("^"+re.escape(slug)+"/")}):
        if isinstance(o.get("detail"),dict): continue
        parts=o["_id"].split("/")
        if len(parts)!=3: continue
        _,level,program=parts
        e=idx.get(program) or {}
        lv0=next((l for l in (u.get("levels") or []) if l.get("level")==level),None) or {}
        li=lv0.get("index")
        level_name=(li.get("level") if isinstance(li,dict) else None) or level
        d={"university":(u.get("info") or {}).get("name") or slug,"university_slug":slug,
           "level":level_name,"program_name":e.get("name") or program.replace("-"," ").title(),
           "field":e.get("field"),"slug":program,"mode":e.get("mode"),
           "fees":{"currency":"USD","total":None,"status":"pending_source"},
           "sources":[],"last_updated":"2026-11-30"}
        db.offerings.update_one({"_id":o["_id"]},{"$set":{"detail":d}})
        n+=1
print("created details",n)
