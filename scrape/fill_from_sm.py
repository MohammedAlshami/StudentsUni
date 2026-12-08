#!/usr/bin/env python3
"""Fill missing requirements and MQA codes from already-scraped StudyMalaysia
records (course pages + listing pages), using strict name matching."""
from __future__ import annotations

import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from match import score_strict  # noqa: E402

BAD = re.compile(r"All fees are in RM|Refer to Univ|Find Your Ideal Course|Explore Similar", re.I)
GOOD = re.compile(r"STPM|UEC|SPM|Diploma|Foundation|A-Level|Bachelor|IELTS|CGPA|Matriculation", re.I)


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]

    records = []  # (slug, name, mqa, requirements)
    for path in glob.glob(os.path.join(HERE, "_batches", "batch-*", "studymalaysia", "*.json")):
        slug = os.path.basename(path)[:-5]
        if slug == "manifest":
            continue
        try:
            data = json.load(open(path))
        except Exception:
            continue
        for r in data:
            records.append((slug, r.get("title"), r.get("mqa"), r.get("requirements")))
    for path in glob.glob(os.path.join(HERE, "_batches", "batch-*", "sm_listing", "*.json")):
        slug = os.path.basename(path)[:-5]
        try:
            data = json.load(open(path))
        except Exception:
            continue
        for r in data:
            records.append((slug, r.get("program"), r.get("mqa"), None))

    by_slug = {}
    for rec in records:
        by_slug.setdefault(rec[0], []).append(rec)

    stats = {"mqa": 0, "req": 0}
    for o in db.offerings.find({}):
        slug = o["_id"].split("/")[0]
        if slug not in by_slug:
            continue
        d = o.get("detail") if isinstance(o.get("detail"), dict) else None
        if not d:
            continue
        name = d.get("program_name")
        if not name:
            continue
        acc = d.get("accreditation")
        need_mqa = not (isinstance(acc, dict) and acc.get("mqa_code"))
        req = d.get("requirements")
        need_req = not (isinstance(req, dict) and req.get("academic_requirement"))
        if not need_mqa and not need_req:
            continue
        best = max(by_slug[slug], key=lambda r: score_strict(name, r[1] or ""))
        if score_strict(name, best[1] or "") < 0.8:
            continue
        sets = {}
        if need_mqa and best[2]:
            sets["detail.accreditation"] = {"mqa_code": best[2], "awarding_country": "Malaysia",
                                            "source": "StudyMalaysia"}
            stats["mqa"] += 1
        if need_req and best[3] and len(best[3]) > 40 and not BAD.search(best[3]) and GOOD.search(best[3]):
            sets["detail.requirements"] = {"academic_requirement": best[3], "source": "StudyMalaysia"}
            stats["req"] += 1
        if sets:
            db.offerings.update_one({"_id": o["_id"]}, {"$set": sets})
    print(stats)


if __name__ == "__main__":
    main()
