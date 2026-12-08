#!/usr/bin/env python3
"""Re-check every fee/detail written for a batch against its source page.

    python3 scrape/verify_fees.py 02

For each offering that has `fees.original.source_url`, the source page is
fetched again and the exact published amount must occur in the page text. The
stored USD total is recomputed from the original amount/rate. A failure is
reported loudly; nothing is silently accepted.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import USD_MYR_RATE  # noqa: E402
from enrich_batch import years  # noqa: E402

UA = "curl/8.5.0"
CACHE: dict[str, str] = {}


def page_text(url: str) -> str | None:
    if url in CACHE:
        return CACHE[url]
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=40)
        if r.status_code != 200:
            return None
        soup = BeautifulSoup(r.text, "lxml")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        text = re.sub(r"\s+", " ", soup.get_text(" ").replace("\xa0", " "))
        CACHE[url] = text
        time.sleep(0.4)
        return text
    except Exception:  # noqa: BLE001
        return None


def variants(amount: float) -> list[str]:
    out = {
        f"{amount:,.2f}", f"{amount:,.0f}", f"{amount:.2f}", f"{amount:.0f}",
        f"{int(amount):,}", str(int(amount)),
    }
    if amount == int(amount):
        out.add(f"{int(amount):,}.00")
    return sorted(out, key=len, reverse=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("batch")
    args = ap.parse_args()

    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]

    report_path = os.path.join(HERE, "_batches", f"batch-{args.batch}", "report.json")
    report = json.load(open(report_path))
    out = {"batch": args.batch, "checked": 0, "passed": 0, "failed": 0, "details": []}

    for slug in report["universities"]:
        offs = db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")})
        for o in offs:
            d = o.get("detail") or {}
            f = d.get("fees") or {}
            orig = f.get("original") or {}
            url = orig.get("source_url")
            if not url or orig.get("amount") is None:
                continue
            out["checked"] += 1
            text = page_text(url)
            rec = {"id": o["_id"], "source": url, "amount": orig.get("amount"),
                   "currency": orig.get("currency"), "issues": []}
            if text is None:
                rec["issues"].append("source page unavailable")
            else:
                amt = float(orig["amount"])
                if not any(v in text for v in variants(amt)):
                    rec["issues"].append(f"amount {amt} not found on source page")
            # Recompute USD.
            expected = amt if orig.get("currency") == "USD" else round(amt / USD_MYR_RATE, 2)
            if orig.get("basis") == "annual":
                dy = years(d.get("duration"))
                if dy:
                    expected = round(expected * dy, 2)
            if f.get("total") is not None and abs(expected - f["total"]) > 0.02:
                rec["issues"].append(f"stored total {f['total']} != recomputed {expected}")
            # Duration / MQA evidence from the detail source page.
            acc = d.get("accreditation") or {}
            src2 = acc.get("source") if isinstance(acc, dict) else None
            if d.get("duration") and src2 and src2 != url:
                t2 = page_text(src2)
                if t2 and d["duration"].lower() not in t2.lower():
                    rec["issues"].append(f"duration '{d['duration']}' not found on detail page")
            if rec["issues"]:
                out["failed"] += 1
            else:
                out["passed"] += 1
            out["details"].append(rec)

    path = os.path.join(HERE, "_batches", f"batch-{args.batch}", "verification.json")
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"checked {out['checked']}: {out['passed']} passed, {out['failed']} failed")
    for r in out["details"]:
        if r["issues"]:
            print("  FAIL", r["id"], "->", "; ".join(r["issues"]))
    print("report:", path)


if __name__ == "__main__":
    main()
