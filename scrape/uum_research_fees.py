#!/usr/bin/env python3
"""Compute UUM research-master and PhD fee totals from official durations.

UUM Postgraduate Academic Handbook 2026, section 10:
  * Master by research, full-time: minimum 2 years = 4 semesters
  * Doctoral (mixed/research), full-time: minimum 3 years = 6 semesters
UUM postgraduate fee page: research tuition RM3,150/semester (local),
RM4,650/semester (international).
"""
from __future__ import annotations

import re

from pymongo import MongoClient
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402

HANDBOOK = "https://oyagsb.uum.edu.my/images/2026/academichandbook/PG%20HANDBOOK%20EDISI%202026.pdf"
FEES = "https://uum.edu.my/index.php/admissions/fees/postgraduate"


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for o in db.offerings.find({"_id": re.compile("^uum/(master|masters|phd|doctorate)/")}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        fees = d.get("fees") if isinstance(d.get("fees"), dict) else {}
        if fees.get("total") is not None:
            continue
        name = d.get("program_name") or ""
        low = name.lower()
        lvl = o["_id"].split("/")[1]
        if lvl in ("master", "masters"):
            if "research" not in low:
                continue
            sems, label = 4, "Master by research (minimum 2 years / 4 semesters)"
        else:
            if "dba" in low or "business administration" in low:
                continue  # DBA is mixed-mode with a different fee structure
            sems, label = 6, "Doctoral research (minimum 3 years / 6 semesters)"
        local = sems * 3150
        intl = sems * 4650
        fee = {
            "currency": "USD", "total": round(usd_from_myr(local), 2),
            "per_year": None, "audience": "local", "verified": False, "estimated": True,
            "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
            "international_total": round(usd_from_myr(intl), 2),
            "original": {"currency": "MYR", "amount": local, "basis": "total",
                         "audience": "local", "source_url": FEES,
                         "source": "uum_research_rates"},
            "notes": (f"{label}: {sems} x RM3,150 = RM{local:,} local; "
                      f"{sems} x RM4,650 = RM{intl:,} international. Tuition only; "
                      f"excludes registration/insurance. Duration: {HANDBOOK}; "
                      f"rates: {FEES}."),
        }
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.fees": fee,
                                          "detail.last_updated": "2026-11-30"}})
        print(o["_id"], local)
        n += 1
    print("applied", n)


if __name__ == "__main__":
    main()
