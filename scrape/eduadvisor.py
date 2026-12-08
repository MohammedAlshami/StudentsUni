#!/usr/bin/env python3
"""Scrape EduAdvisor course pages (published tuition, scholarship-adjusted shown
separately) for universities not covered elsewhere."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import get, USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402

UNIS = {
    "unirazak": "universiti-tun-abdul-razak-unirazak",
    "southern": "southern-university-college",
    "unmc": "university-of-nottingham-malaysia",
}


def course_links(base: str) -> list[str]:
    seen, links = set(), []
    for page in range(1, 8):
        html = get(f"{base}/all-courses?page={page}")
        if not html:
            break
        found = set(re.findall(r'href="(' + re.escape(base) + r'/[a-z0-9\-]+)"', html))
        new = [u for u in found if u not in seen]
        if not new:
            break
        for u in new:
            seen.add(u)
            links.append(u)
    return links


def parse_course(url: str) -> dict | None:
    html = get(url)
    if not html:
        return None
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    text = re.sub(r"\s+", " ", s.get_text(" ").replace("\xa0", " "))
    h1 = s.find("h1")
    name = re.sub(r"\s+", " ", h1.get_text(" ")).strip() if h1 else None
    if not name:
        return None
    m = re.search(r"Tuition fees\s*(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)", text, re.I)
    if not m:
        return None
    return {"program": name, "total_myr": float(m.group(1).replace(",", "")),
            "source_url": url}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "eduadvisor")
    os.makedirs(outdir, exist_ok=True)

    for slug in args.slugs:
        ed = UNIS.get(slug)
        if not ed:
            continue
        base = f"https://eduadvisor.my/university/{ed}"
        links = course_links(base)
        rows = []
        for u in links[:80]:
            r = parse_course(u)
            if r:
                rows.append(r)
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"== {slug}: {len(links)} courses, {len(rows)} with tuition")
        if not args.apply or not rows:
            continue
        applied = 0
        for o in db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            n = d.get("program_name")
            if not n or (d.get("fees") or {}).get("total") is not None:
                continue
            cand = [r for r in rows if score_strict(n, r["program"]) >= 0.8]
            if not cand:
                continue
            r = min(cand, key=lambda x: x["total_myr"])
            fees = {
                "currency": "USD", "total": round(usd_from_myr(r["total_myr"]), 2),
                "per_year": None, "audience": "local", "verified": False, "estimated": True,
                "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                "original": {"currency": "MYR", "amount": r["total_myr"], "basis": "total",
                             "audience": "local", "source_url": r["source_url"], "source": "eduadvisor"},
                "notes": f"EduAdvisor published tuition RM {r['total_myr']:,.0f} ({r['source_url']}). "
                         f"Converted at {USD_MYR_RATE} ({RATE_DATE}).",
            }
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"   applied {applied}")


if __name__ == "__main__":
    main()
