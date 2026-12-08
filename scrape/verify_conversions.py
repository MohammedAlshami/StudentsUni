#!/usr/bin/env python3
"""Verify every USD conversion in the database against its preserved original."""
import json, os, sys
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE

def main():
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    checked = failed = 0; fails = []
    for o in db.offerings.find({"detail.fees.original.currency": "MYR"}):
        f = o["detail"]["fees"]; orig = f["original"]
        checked += 1
        if "total" not in orig:
            continue
        exp_total = round(float(orig["total"]) / USD_MYR_RATE, 2)
        if abs(exp_total - f["total"]) > 0.011:
            failed += 1; fails.append((o["_id"], "total", f["total"], exp_total))
        if orig.get("per_year") is not None and f.get("per_year") is not None:
            exp_py = round(float(orig["per_year"]) / USD_MYR_RATE, 2)
            if abs(exp_py - f["per_year"]) > 0.011:
                failed += 1; fails.append((o["_id"], "per_year", f["per_year"], exp_py))
    print(f"offerings checked: {checked}, failures: {failed}, rate: {USD_MYR_RATE}")
    for x in fails[:10]: print(" FAIL", x)
    json.dump({"checked": checked, "failed": failed, "rate": USD_MYR_RATE,
               "failures": fails[:100]},
              open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "_batches", "conversion-verification.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
