#!/usr/bin/env python3
"""Aggregate every batch report into one master coverage report."""
from __future__ import annotations

import glob
import json
import os
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "_batches")


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    priv = [u["_id"] for u in db.universities.find(
        {"info.type": {"$in": ["private-university", "private-university-college"]}},
        {"_id": 1})]
    offs = [o for o in db.offerings.find({}) if o["_id"].split("/")[0] in priv]
    def c(pred):
        return sum(1 for o in offs if pred(o.get("detail") or {}))
    totals = {
        "private_offerings": len(offs),
        "fees": c(lambda d: d.get("fees", {}).get("total") is not None),
        "fees_verified": c(lambda d: d.get("fees", {}).get("verified") is True),
        "conversions_verified": c(lambda d: d.get("fees", {}).get("conversion_verified") is True),
        "source_checked": c(lambda d: d.get("fees", {}).get("source_checked") is True),
        "fee_not_found": c(lambda d: d.get("fees", {}).get("status") == "not_found"),
        "requirements": c(lambda d: bool(d.get("requirements"))),
        "duration": c(lambda d: bool(d.get("duration"))),
        "intakes": c(lambda d: bool(d.get("intakes"))),
        "mqa": c(lambda d: bool((d.get("accreditation") or {}).get("mqa_code")
                                  if isinstance(d.get("accreditation"), dict) else None)),
    }

    rows = []
    for path in sorted(glob.glob(os.path.join(B, "batch-*", "report.json"))):
        r = json.load(open(path))
        if "universities" not in r:
            continue
        b = os.path.basename(os.path.dirname(path)).replace("batch-", "")
        for slug, v in r["universities"].items():
            rows.append({
                "batch": b, "slug": slug,
                "offerings": v.get("offerings"), "matched": v.get("matched"),
                "fee_verified": v.get("fee_verified"),
                "conflicts": v.get("fee_conflicts"),
                "unmatched": len(v.get("skipped") or []),
                "error": v.get("error"),
            })
    rows.sort(key=lambda x: (x["slug"]))

    def pct(a, b):
        return f"{100*a/b:.0f}%" if b else "-"

    lines = ["# Private-university scraping — master report", "",
             f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", "",
             "## Database coverage (all private institutions)", "",
             "| metric | count | share |", "|---|---:|---:|"]
    for k in ("fees", "fees_verified", "conversions_verified", "source_checked",
              "fee_not_found", "requirements", "duration", "intakes", "mqa"):
        lines.append(f"| {k.replace('_',' ')} | {totals[k]} | {pct(totals[k], totals['private_offerings'])} |")
    lines += ["", f"Private offerings: {totals['private_offerings']}", "",
              "## Per-university batch results", "",
              "| batch | university | offerings | matched | fees verified | conflicts |",
              "|---|---|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f"| {r['batch']} | {r['slug']} | {r['offerings']} | {r['matched']} | "
                     f"{r['fee_verified']} | {r['conflicts']} |")
    missing = [r["slug"] for r in rows if not r["matched"]]
    lines += ["", "## Universities with no matched programmes yet", "",
              ", ".join(missing) if missing else "none", ""]
    out = os.path.join(B, "MASTER_REPORT.md")
    open(out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:20]))
    print("...")
    print("wrote", out)


if __name__ == "__main__":
    main()
