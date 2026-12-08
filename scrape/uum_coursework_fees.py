#!/usr/bin/env python3
"""Compute UUM coursework-master/diploma fee totals from handbook credit hours."""
from __future__ import annotations

import os
import sys

from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402

HANDBOOK = "https://sefb.uum.edu.my/images/postgraduate_handbook/pg_handbook_2021-2022.pdf"
FEES = "https://uum.edu.my/index.php/admissions/fees/postgraduate"

# programme name fragment -> (credits, local rate, international rate, level note)
COURSEWORK = {
    "Master of Commercial Law": (40, 350, 550),
    "Master of Corporate Law": (40, 350, 550),
    "Master of Human Resource Law": (40, 350, 550),
    "Master in Islamic Finance and Banking": (42, 350, 550),
    "Master of Science (Counselling)": (55, 350, 550),
    "Master of Science (Information Technology)": (41, 350, 550),
    "Postgraduate Diploma in Education": (40, 250, 450),
    "Postgraduate Diploma in Higher Education Learning and Teaching": (30, 250, 450),
}
RESEARCH_MASTERS = {"Master of Law": 4}  # 4 semesters research rate


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for o in db.offerings.find({"_id": {"$regex": "^uum/(master|masters)/"}}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        fees = d.get("fees") if isinstance(d.get("fees"), dict) else {}
        if fees.get("total") is not None:
            continue
        name = d.get("program_name") or ""
        if name in RESEARCH_MASTERS:
            sems = RESEARCH_MASTERS[name]
            local, intl = sems * 3150, sems * 4650
            notes = (f"Master by research (minimum 2 years / 4 semesters): "
                     f"{sems} x RM3,150 = RM{local:,} local; {sems} x RM4,650 = "
                     f"RM{intl:,} international. Duration {HANDBOOK}; rates {FEES}.")
        else:
            hit = next((k for k in COURSEWORK if name.startswith(k) or k in name), None)
            if not hit:
                continue
            credits, rl, ri = COURSEWORK[hit]
            local, intl = credits * rl, credits * ri
            notes = (f"Coursework total: RM{rl}/credit x {credits} credits = "
                     f"RM{local:,} local; RM{ri}/credit = RM{intl:,} international. "
                     f"Credits from {HANDBOOK}; rates {FEES}. Tuition only.")
        fee = {
            "currency": "USD", "total": round(usd_from_myr(local), 2),
            "per_year": None, "audience": "local", "verified": False, "estimated": True,
            "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
            "international_total": round(usd_from_myr(intl), 2),
            "original": {"currency": "MYR", "amount": local, "basis": "total",
                         "audience": "local", "source_url": FEES,
                         "source": "uum_official_rates"},
            "notes": notes,
        }
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.fees": fee,
                                          "detail.last_updated": "2026-11-30"}})
        print(name, local)
        n += 1
    print("applied", n)


if __name__ == "__main__":
    main()
