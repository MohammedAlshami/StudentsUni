#!/usr/bin/env python3
"""Apply UMPSA's official university-wide entry requirements as a flagged fallback."""
from __future__ import annotations

import re

from pymongo import MongoClient

SRC = "https://admission.umpsa.edu.my/bs-ugpg-2026"
UMPSA_GENERAL = (
    "Syarat Am Universiti (UMPSA BUKU SYARAT 2026): "
    "1. Memiliki Sijil Pelajaran Malaysia (SPM) atau setaraf; "
    "2. KEPUJIAN (GRED C) dalam matapelajaran BAHASA MELAYU; "
    "3. LULUS (GRED E) dalam mata pelajaran SEJARAH mulai tahun 2013. "
    "Programme-specific requirements are not published in the reachable UMPSA sources."
)


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for o in db.offerings.find({"_id": re.compile("^umpsa/")}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        if d.get("legacy_index"):
            continue
        rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        if rq.get("academic_requirement"):
            continue
        rq = dict(rq)
        rq.update({"academic_requirement": UMPSA_GENERAL, "source_url": SRC,
                   "source": "umpsa_general", "specific_requirement_found": False})
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.requirements": rq,
                                          "detail.last_updated": "2026-11-30"}})
        n += 1
    print("umpsa general requirements applied", n)


if __name__ == "__main__":
    main()
