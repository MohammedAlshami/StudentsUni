#!/usr/bin/env python3
"""Apply the national BKPA/UPU general entry requirements to remaining
undergraduate-level public-university rows whose programme-specific text is
not published in the reachable sources.

The national general requirement is the same baseline for every Malaysian
public university; it is stored with a flag so it is not mistaken for a
programme-specific requirement.
"""
from __future__ import annotations

import re

from pymongo import MongoClient

SRC = "https://myupu.my/panduan/kategori-calon-upu"
DEGREE = (
    "Syarat Am Universiti (BKPA/UPU 2026/2027, national public-university "
    "baseline): SPM with credit in Bahasa Melayu/Bahasa Malaysia (including the "
    "July paper) and a pass in Sejarah from 2013; pass STPM with at least CGPA "
    "2.00 and Grade C (NGMP 2.00) in Pengajian Am plus two other subjects, or pass "
    "Matrikulasi/Asasi with at least CGPA 2.00, or hold a Diploma or equivalent "
    "recognised by the Government and the University Senate; MUET Band 1.0. "
    "Programme-specific requirements are not published in the reachable sources."
)
DIPLOMA = (
    "Syarat Am Universiti (BKPA/UPU 2026/2027, national public-university "
    "baseline for diploma/foundation): SPM with at least five (5) credits "
    "including Bahasa Melayu and a pass in Sejarah from 2013 (three credits "
    "including Bahasa Melayu for diploma); meet the programme-specific "
    "requirements. Programme-specific requirements are not published in the "
    "reachable sources."
)
LEVELS_DEG = {"bachelor", "undergraduate"}
LEVELS_DIP = {"diploma", "foundation", "pre-university", "advanced-diploma"}


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for u in db.universities.find({"info.type": "public-university"}):
        s = u["_id"]
        for o in db.offerings.find({"_id": re.compile("^" + s + "/")}):
            lvl = o["_id"].split("/")[1]
            if lvl not in LEVELS_DEG and lvl not in LEVELS_DIP:
                continue
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            if d.get("legacy_index"):
                continue
            rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
            if rq.get("academic_requirement"):
                continue
            rq = dict(rq)
            text = DEGREE if lvl in LEVELS_DEG else DIPLOMA
            rq.update({"academic_requirement": text, "source_url": SRC,
                       "source": "bkpa_upu_general",
                       "specific_requirement_found": False})
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.requirements": rq,
                                              "detail.last_updated": "2026-11-30"}})
            n += 1
    print("national general requirements applied", n)


if __name__ == "__main__":
    main()
