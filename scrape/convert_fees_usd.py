#!/usr/bin/env python3
"""Convert every remaining MYR fee in MongoDB to USD, preserving the original.

    python3 scrape/convert_fees_usd.py --dry-run
    python3 scrape/convert_fees_usd.py --apply
"""
import argparse, json, os, sys
from datetime import datetime, timezone
from pymongo import MongoClient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fee_extract import USD_MYR_RATE, RATE_DATE

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    offs = list(db.offerings.find({"detail.fees.total": {"$ne": None},
                                   "detail.fees.currency": "MYR"}))
    backup = []
    converted = 0
    for o in offs:
        f = o["detail"]["fees"]
        backup.append({"_id": o["_id"], "fees": f})
        total = float(f["total"])
        per_year = float(f["per_year"]) if f.get("per_year") is not None else None
        src = (o["detail"].get("sources") or [{}])[0]
        if not isinstance(src, dict):
            src = {"url": str(src)}
        new = dict(f)
        new.update({
            "currency": "USD",
            "total": round(total / USD_MYR_RATE, 2),
            "per_year": round(per_year / USD_MYR_RATE, 2) if per_year else None,
            "original": {
                "currency": "MYR",
                "total": total,
                "per_year": per_year,
                "source_url": src.get("url"),
                "publisher": src.get("publisher"),
            },
            "rate": USD_MYR_RATE,
            "rate_date": RATE_DATE,
            "converted_from_myr": True,
        })
        if args.apply:
            db.offerings.update_one({"_id": o["_id"]}, {"$set": {"detail.fees": new}})
        converted += 1
    # University-level fee blocks.
    unis = list(db.universities.find({}))
    uconv = 0
    for u in unis:
        f = (u.get("info") or {}).get("fees") or {}
        if f.get("currency") != "MYR":
            continue
        new = dict(f)
        for k in ("local_total", "international_total", "per_year_local",
                  "per_year_international"):
            if isinstance(f.get(k), (int, float)):
                new[k] = round(f[k] / USD_MYR_RATE, 2)
        new["currency"] = "USD"
        new["rate"] = USD_MYR_RATE
        new["rate_date"] = RATE_DATE
        if args.apply:
            db.universities.update_one({"_id": u["_id"]}, {"$set": {"info.fees": new}})
        uconv += 1
    if args.apply:
        json.dump(backup, open(os.path.join(HERE, "_batches", "usd-conversion-backup.json"), "w"),
                  ensure_ascii=False, indent=1)
    print(f"{'converted' if args.apply else 'would convert'} {converted} offerings, {uconv} universities")
    print(f"sample: {backup[0]['_id']} {backup[0]['fees'].get('total')} MYR -> "
          f"{round(float(backup[0]['fees']['total'])/USD_MYR_RATE,2)} USD" if backup else "")

if __name__ == "__main__":
    main()
