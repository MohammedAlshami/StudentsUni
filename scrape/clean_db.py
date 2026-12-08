#!/usr/bin/env python3
"""Remove low-quality/boilerplate detail values written by earlier passes."""
import re, sys
from pymongo import MongoClient

BAD_REQ = re.compile(r"All fees are in RM|Refer to Univ|Find Your Ideal Course|Explore Similar Programmes", re.I)
GOOD_REQ = re.compile(r"STPM|UEC|SPM|Diploma|Foundation|A-Level|Bachelor|IELTS|CGPA|Matriculation", re.I)
MQA = re.compile(r"\b((?:MQA/(?:FA|PA|SWA|SA|WA)?\s?\d{1,5})|(?:[NR]\d?/\d+(?:/\d+)+)|(?:KPT/[A-Z0-9()/]+)|(?:JPT/[A-Z0-9()/]+))")
DUR_JUNK = re.compile(r"\|\s*(?:Full|Part)[- ]?time|Mode of Study|Study Type|Level of Study|Intakes", re.I)

def main():
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    stats = {"req_removed": 0, "mqa_fixed": 0, "dur_fixed": 0}
    for o in db.offerings.find({}):
        sets, unsets = {}, {}
        d = o.get("detail") or {}
        req = d.get("requirements") or {}
        if not isinstance(req, dict):
            req = {}
        ar = req.get("academic_requirement")
        if ar and (BAD_REQ.search(ar) or not GOOD_REQ.search(ar) or len(ar) < 40):
            unsets["detail.requirements.academic_requirement"] = ""
            if req.get("source_url", "").find("studymalaysia.com") >= 0:
                unsets["detail.requirements.source_url"] = ""
            stats["req_removed"] += 1
        acc = d.get("accreditation") or {}
        if isinstance(acc, dict) and acc.get("mqa_code"):
            m = MQA.search(acc["mqa_code"])
            if m and m.group(1) != acc["mqa_code"]:
                sets["detail.accreditation.mqa_code"] = m.group(1)
                stats["mqa_fixed"] += 1
        dur = d.get("duration")
        if isinstance(dur, str) and DUR_JUNK.search(dur):
            sets["detail.duration"] = DUR_JUNK.split(dur)[0].strip()
            stats["dur_fixed"] += 1
        if sets or unsets:
            op = {}
            if sets: op["$set"] = sets
            if unsets: op["$unset"] = unsets
            db.offerings.update_one({"_id": o["_id"]}, op)
    print(stats)

if __name__ == "__main__":
    main()
