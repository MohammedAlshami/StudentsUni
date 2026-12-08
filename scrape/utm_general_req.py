#!/usr/bin/env python3
"""Apply official university-wide entry requirements as a flagged fallback."""
from __future__ import annotations

import re

from pymongo import MongoClient

UTM_SRC = "https://admission.utm.my/entry-requirements-ug-malaysian"
UTM_GENERAL = (
    "General University Requirements, UTM Sesi 2026/2027: Pass SPM with at least "
    "Grade C in Bahasa Melayu/Bahasa Malaysia (July Paper) and Grade E in History "
    "(from 2013); pass Matrikulasi KPM / Asasi Sains UM / Asasi UKM / Asasi UiTM "
    "with at least CGPA 2.00, or pass STPM with at least CGPA 2.00 including Grade C "
    "in Pengajian Am and two other subjects, or an equivalent qualification recognised "
    "by the University; MUET Band 1.0. Programme-specific requirements are not "
    "published in the reachable UTM sources."
)


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for o in db.offerings.find({"_id": re.compile("^utm/")}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        if d.get("legacy_index"):
            continue
        rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        if rq.get("academic_requirement"):
            continue
        rq = dict(rq)
        rq.update({"academic_requirement": UTM_GENERAL, "source_url": UTM_SRC,
                   "source": "utm_general", "specific_requirement_found": False})
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.requirements": rq,
                                          "detail.last_updated": "2026-11-30"}})
        n += 1
    print("utm general requirements applied", n)


if __name__ == "__main__":
    main()
