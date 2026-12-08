#!/usr/bin/env python3
"""UUM mixed-mode totals using documented minimum dissertation periods.

Sources:
  * UUM Postgraduate Academic Handbook 2026, 25.8.3: a mixed-mode dissertation
    may be completed within a minimum of two (2) semesters.
  * UUM fee page: DBA RM550/credit + RM7,350/dissertation semester;
    doctoral mixed (except DBA) RM500/credit + RM3,750/semester;
    master's coursework RM350/credit + RM3,150/semester for 12+ credit dissertation.
  * DBA 82 credits (33 coursework + 49 dissertation); EdD 89 (53 + 36);
    MSc Intelligent System 40 (20 + 20).
Totals are therefore minimum totals; the final amount depends on completion time.
"""
from __future__ import annotations

import os
import sys

from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402

FEES = "https://uum.edu.my/index.php/admissions/fees/postgraduate"
HB = "https://oyagsb.uum.edu.my/images/2026/academichandbook/PG%20HANDBOOK%20EDISI%202026.pdf"

# name -> (coursework credits, local credit rate, intl credit rate,
#          dissertation semesters, local sem rate, intl sem rate, label)
PLAN = {
    "Doctor of Business Administration": (33, 550, 650, 2, 7350, 8820, "DBA"),
    "Doctor of Education": (53, 500, 650, 2, 3750, 5250, "EdD"),
    "Master of Science (Intelligent System)": (20, 350, 550, 2, 3150, 4650,
                                               "MSc Intelligent System (mixed mode)"),
}


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for o in db.offerings.find({"_id": {"$regex": "^uum/"}}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        fees = d.get("fees") if isinstance(d.get("fees"), dict) else {}
        if fees.get("total") is not None:
            continue
        name = d.get("program_name") or ""
        hit = next((k for k in PLAN if name.startswith(k)), None)
        if not hit:
            continue
        credits, rl, ri, diss_sems, sl, si, label = PLAN[hit]
        local = credits * rl + diss_sems * sl
        intl = credits * ri + diss_sems * si
        note = (f"{label} minimum total: {credits} coursework credits x RM{rl} = "
                f"RM{credits*rl:,} + {diss_sems} dissertation semesters x RM{sl} = "
                f"RM{diss_sems*sl:,}; total RM{local:,} local / RM{intl:,} international. "
                f"Dissertation minimum 2 semesters per handbook 25.8.3; final total "
                f"depends on completion time. Tuition only. Sources: {FEES} ; {HB}.")
        fee = {"currency": "USD", "total": round(usd_from_myr(local), 2),
               "per_year": None, "audience": "local", "verified": False,
               "estimated": True, "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
               "international_total": round(usd_from_myr(intl), 2),
               "original": {"currency": "MYR", "amount": local, "basis": "total",
                            "audience": "local", "source_url": FEES,
                            "source": "uum_mixed_mode_minimum"},
               "notes": note}
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.fees": fee,
                                          "detail.last_updated": "2026-11-30"}})
        print(name, local)
        n += 1
    print("applied", n)


if __name__ == "__main__":
    main()
