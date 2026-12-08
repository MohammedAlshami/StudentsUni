#!/usr/bin/env python3
"""Apply UMT's official university-wide entry requirements as a flagged fallback."""
from __future__ import annotations

import re

from pymongo import MongoClient

SRC = ("https://akademik.umt.edu.my/wp-content/uploads/2026/11/"
       "PERATURAN_AKADEMIK_EDISI_10_14.07.2026-6.pdf")
UMT_GENERAL = (
    "Syarat Am Universiti (UMT, Peraturan Akademik Edisi 10): "
    "SPM with at least five (5) credits including Bahasa Melayu and a pass in "
    "Sejarah from 2013; for STPM: SPM credit in Bahasa Melayu/Bahasa Malaysia and "
    "pass in Sejarah, STPM with at least CGPA 2.00 and Grade C in three subjects "
    "including Pengajian Am, MUET Band 1; for Matrikulasi/Asasi: SPM credit in "
    "Bahasa Melayu and pass in Sejarah, Matrikulasi KPM/Asasi Sains UM/Asasi UiTM "
    "with at least CGPA 2.00, MUET Band 1; for STAM: STAM at least Pangkat Jayyid "
    "and MUET Band 1; for Diploma: a Diploma or equivalent recognised by the "
    "Government and the University Senate. Programme-specific requirements are not "
    "published in the reachable UMT sources."
)


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for o in db.offerings.find({"_id": re.compile("^umt/")}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        if d.get("legacy_index"):
            continue
        rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        if rq.get("academic_requirement"):
            continue
        rq = dict(rq)
        rq.update({"academic_requirement": UMT_GENERAL, "source_url": SRC,
                   "source": "umt_general", "specific_requirement_found": False})
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.requirements": rq,
                                          "detail.last_updated": "2026-11-30"}})
        n += 1
    print("umt general requirements applied", n)


if __name__ == "__main__":
    main()
