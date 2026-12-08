#!/usr/bin/env python3
"""Attach UiTM's official General University Requirements to programmes whose
programme-specific entry requirements are not published in any reachable source.

The text is taken verbatim from the BUKU-SYARAT 2026 "Syarat Am Universiti"
block that applies to every UiTM bachelor programme.
"""
from __future__ import annotations

import re

from pymongo import MongoClient

SRC = "https://melaka.uitm.edu.my/images/bahagian/hea/UiTM-BUKU-SYARAT-2026.pdf"
GENERAL = (
    "Syarat Am Universiti (General University Requirements, BUKU-SYARAT 2026): "
    "Lulus SPM/setaraf dengan baik; Lulus Sejarah (mula diguna pakai SPM 2013); "
    "Kepujian dalam Bahasa Melayu/Bahasa Malaysia di peringkat SPM/setaraf; "
    "Lulus STPM dengan Gred C (NGMP 2.00) dalam tiga mata pelajaran termasuk "
    "Pengajian Am dan sekurang-kurangnya PNGK 2.00, atau Lulus Matrikulasi KPM/"
    "Asasi Sains UM/ASASIpintar UKM/Asasi UiTM dengan sekurang-kurangnya PNGK 2.00, "
    "atau Lulus Diploma dari IPT yang diiktiraf oleh Kerajaan Malaysia; "
    "Malaysian University English Test (MUET) Band 1. "
    "Programme-specific requirements are not published in the reachable UiTM sources."
)


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for o in db.offerings.find({"_id": re.compile("^uitm/undergraduate/")}):
        d = o.get("detail") or {}
        rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        if rq.get("academic_requirement"):
            continue
        rq = dict(rq)
        rq.update({"academic_requirement": GENERAL, "source_url": SRC,
                   "source": "uitm_buku_general", "specific_requirement_found": False})
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.requirements": rq,
                                          "detail.last_updated": "2026-11-30"}})
        n += 1
    print("general requirements applied", n)


if __name__ == "__main__":
    main()
