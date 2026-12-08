#!/usr/bin/env python3
"""Apply UKM's official university-wide entry requirements as a flagged fallback."""
from __future__ import annotations

import re

from pymongo import MongoClient

SRC = ("https://www.ukm.my/akademik/wp-content/uploads/2026/02/"
       "BUKU-SYARAT-KEMASUKAN-PROGRAM-ASAASIPINTAR-DAN-PRASISWAZAH-UKM-"
       "SESI-AKADEMIK-20262027-10022026.pdf")
UKM_GENERAL = (
    "Syarat Am Universiti (UKM Sesi Akademik 2026/2027): SPM with credit in "
    "Bahasa Melayu/Bahasa Malaysia (or Bahasa Melayu/Bahasa Malaysia Kertas Julai) "
    "and pass in Sejarah from 2013; pass STPM 2025 or earlier with at least "
    "CGPA 2.00 including Grade C (NGMP 2.00) in Pengajian Am and two other subjects, "
    "or pass Asasi/Matrikulasi with at least CGPA 2.00, or STAM with at least "
    "Pangkat Jayyid, or a Diploma/equivalent recognised by the University Senate "
    "and MQA, or Pre-U Sekolah Sukan Malaysia; MUET Band 1.0; and fulfil the "
    "programme-specific requirements. Programme-specific requirements are not "
    "published in the reachable UKM sources."
)


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for o in db.offerings.find({"_id": re.compile("^ukm/")}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        if d.get("legacy_index"):
            continue
        rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        if rq.get("academic_requirement"):
            continue
        rq = dict(rq)
        rq.update({"academic_requirement": UKM_GENERAL, "source_url": SRC,
                   "source": "ukm_general", "specific_requirement_found": False})
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.requirements": rq,
                                          "detail.last_updated": "2026-11-30"}})
        n += 1
    print("ukm general requirements applied", n)


if __name__ == "__main__":
    main()
