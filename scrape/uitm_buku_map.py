#!/usr/bin/env python3
"""Hand-checked UiTM offering -> BUKU-SYARAT code map.

Only pairs where the programme identity is unambiguous are listed.  The body is
the official BUKU-SYARAT 2026 page text for that code (Syarat Am + Syarat Khas).
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUKU = os.path.join(HERE, "_batches", "batch-pub", "uitm_buku.json")
SRC = "https://melaka.uitm.edu.my/images/bahagian/hea/UiTM-BUKU-SYARAT-2026.pdf"

MAP = {
    "uitm/undergraduate/bachelor-of-science-town-regional-planning-hons": "BE221",
    "uitm/undergraduate/bachelor-of-science-quantity-surveying-hons": "BE254",
    "uitm/undergraduate/bachelor-of-science-property-management-hons": "BE255",
    "uitm/undergraduate/bachelor-of-finance-hons": "BA272",
    "uitm/undergraduate/bachelor-of-insurance-hons": "BA271",
    "uitm/undergraduate/bachelor-of-science-exercise-and-sports-science-hons": "SR243",
    "uitm/diploma/diploma-in-library-informatics": "SI144",
    "uitm/diploma/diploma-in-dental-surgery-assistant": "DS110",
    # close official equivalents (programme renamed in the English catalogue)
    "uitm/undergraduate/bachelor-of-agribusiness-management-hons": "AT243",
    "uitm/undergraduate/bachelor-of-environmental-health-hons": "HS243",
    "uitm/undergraduate/bachelor-of-science-cellular-molecular-biology-hons": "AS264",
    "uitm/undergraduate/bachelor-of-science-polymer-technology-hons": "AS263",
}


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    book = json.load(open(BUKU))
    n = 0
    for oid, code in MAP.items():
        o = db.offerings.find_one({"_id": oid})
        if not o:
            print("missing offering", oid)
            continue
        body = (book.get(code) or {}).get("requirements", "")
        if len(body) < 150:
            print("no body", code, len(body))
            continue
        d = o.get("detail") or {}
        rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        if rq.get("academic_requirement"):
            continue
        rq = dict(rq)
        rq.update({"academic_requirement": body[:8000], "source_url": SRC,
                   "source": "uitm_buku_syarat", "code": code})
        db.offerings.update_one({"_id": oid},
                                {"$set": {"detail.requirements": rq,
                                          "detail.last_updated": "2026-11-30"}})
        print("attached", code, "->", oid)
        n += 1
    print("applied", n)


if __name__ == "__main__":
    main()
