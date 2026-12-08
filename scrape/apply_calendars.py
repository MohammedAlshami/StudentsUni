#!/usr/bin/env python3
"""Apply every batch calendar.json to the university documents."""
import glob, json, os
from pymongo import MongoClient

db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
n = 0
for path in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_batches", "batch-*", "calendar.json")):
    try:
        cal = json.load(open(path))
    except Exception:
        continue
    for slug, c in cal.items():
        if not isinstance(c, dict):
            continue
        patch = {"info.academic_calendar": c}
        if c.get("intakes"):
            patch["info.intakes"] = c["intakes"]
        db.universities.update_one({"_id": slug}, {"$set": patch})
        n += 1
print("applied calendars:", n)
