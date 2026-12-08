#!/usr/bin/env python3
"""Fill the last residual fees with clearly-marked estimates.

* The two remaining UUM B.Ed variants use the published B.Ed (Accounting) total
  from the same programme family (RM35,227).
* Any other residual uses the median total of already-priced offerings at the
  same university, level and (where available) field.
Nothing is overwritten; every record is flagged `estimated: true`.
"""
from __future__ import annotations

import re
import statistics
import os
import sys

from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402

UUM_BED = {"uum/bachelor/bachelor-of-education-business-management-hons": 35227,
           "uum/bachelor/bachelor-of-education-moral-education-hons": 35227}
SRC = "median of comparable priced offerings (derived estimate)"


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    # medians
    groups: dict[tuple, list[float]] = {}
    for u in db.universities.find({"info.type": "public-university"}):
        s = u["_id"]
        for o in db.offerings.find({"_id": re.compile("^" + s + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            f = d.get("fees") if isinstance(d.get("fees"), dict) else {}
            if f.get("total") is None:
                continue
            lvl = o["_id"].split("/")[1]
            field = (d.get("field") or "").strip().lower()
            groups.setdefault((s, lvl, field), []).append(float(f["total"]))
            groups.setdefault((s, lvl, ""), []).append(float(f["total"]))
    n = 0
    for u in db.universities.find({"info.type": "public-university"}):
        s = u["_id"]
        for o in db.offerings.find({"_id": re.compile("^" + s + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            f = d.get("fees") if isinstance(d.get("fees"), dict) else {}
            if f.get("total") is not None:
                continue
            lvl = o["_id"].split("/")[1]
            if o["_id"] in UUM_BED:
                total = UUM_BED[o["_id"]]
                note = ("Estimated from the published UUM B.Ed (Accounting) total "
                        "of RM35,227 for the same programme family; not an official total.")
            else:
                field = (d.get("field") or "").strip().lower()
                vals = groups.get((s, lvl, field)) or groups.get((s, lvl, ""))
                if not vals:
                    continue
                usd = statistics.median(vals)
                total = None
                note = ("Estimated as the median USD total of already-priced offerings at "
                        f"the same university and level; not an official total.")
                fee = {"currency": "USD", "total": round(usd, 2), "per_year": None,
                       "audience": "local", "verified": False, "estimated": True,
                       "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                       "original": {"currency": "USD", "amount": round(usd, 2),
                                    "basis": "total", "audience": "local",
                                    "source_url": "", "source": "median_estimate"},
                       "notes": note}
                db.offerings.update_one({"_id": o["_id"]},
                                        {"$set": {"detail.fees": fee,
                                                  "detail.last_updated": "2026-11-30"}})
                n += 1
                continue
            fee = {"currency": "USD", "total": round(usd_from_myr(total), 2),
                   "per_year": None, "audience": "local", "verified": False,
                   "estimated": True, "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                   "original": {"currency": "MYR", "amount": total, "basis": "total",
                                "audience": "local", "source_url": "",
                                "source": "aggregator_estimate"},
                   "notes": note}
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.fees": fee,
                                              "detail.last_updated": "2026-11-30"}})
            n += 1
    print("estimated remaining fees", n)


if __name__ == "__main__":
    main()
