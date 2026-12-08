#!/usr/bin/env python3
"""Scrape easyuni.my per-course fee blocks (local + foreign, per year).

    python3 scrape/easyuni_my.py --apply pu luct mahsa unirazak
"""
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
    "luct": "limkokwing-university-of-creative-technology-212",
    "mahsa": "mahsa-university-213",
    "pu": "perdana-university-10242",
    "unirazak": "universiti-tun-abdul-razak-unirazak-274",
    "msu": "management-science-university-msu-218",
    "segi": "segi-university-246",
    "klust": "kuala-lumpur-university-of-science-and-infrastructure-klust-209",
    "cityu": "city-university-malaysia-10212",
    "unmc": "university-of-nottingham-malaysia-9990",
    "amu": "asia-metropolitan-university-amu-11032",
    "fcuc": "first-city-university-college-65",
    "saito": "saito-university-college-11670",
}

PAT = re.compile(
    r'Select course\s+(?P<seg>.{0,220}?)\s*Estimated cost per year\s*MYR\s*'
    r'(?P<local>[0-9][0-9,]*)\s*\(local\)\s*MYR\s*(?P<foreign>[0-9][0-9,]*)\s*\(foreign\)'
    r'\s*Intakes\s*(?P<intakes>[A-Za-z, ]{0,80})', re.I)


def parse_courses(html: str, url: str) -> list[dict]:
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    txt = re.sub(r"\s+", " ", s.get_text(" ").replace("\xa0", " "))
    rows = []
    for m in PAT.finditer(txt):
        seg = re.sub(r"\s+", " ", m.group("seg")).strip()
        dm = re.search(r"(\d+(?:\.\d+)?)\s*(years?|months?)\s*,?\s*Full-time\s*$", seg, re.I)
        if not dm:
            continue
        prefix = seg[:dm.start()].strip()
        name = prefix
        for k in range(1, len(prefix)):
            a, b = prefix[:k].strip(), prefix[k:].strip()
            if a and a == b:
                name = a
                break
        years = float(dm.group(1))
        if dm.group(2).lower().startswith("month"):
            years = years / 12
        rows.append({
            "program": name, "local_myr": float(m.group("local").replace(",", "")),
            "foreign_myr": float(m.group("foreign").replace(",", "")),
            "years": years, "intakes": [x.strip() for x in m.group("intakes").split(",") if x.strip()],
            "source_url": url,
        })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "easyuni_my")
    os.makedirs(outdir, exist_ok=True)

    for slug in args.slugs:
        ed = UNIS.get(slug)
        if not ed:
            continue
        url = f"https://www.easyuni.my/malaysia/{ed}/courses/"
        html = get(url)
        rows = parse_courses(html, url) if html else []
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"== {slug}: {len(rows)} courses with fees")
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
            r = min(cand, key=lambda x: x["foreign_myr"])
            per_year_usd = usd_from_myr(r["foreign_myr"])
            total_usd = round(per_year_usd * r["years"], 2)
            fees = {
                "currency": "USD", "total": total_usd, "per_year": per_year_usd,
                "audience": "international", "verified": False, "estimated": True,
                "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                "original": {"currency": "MYR", "per_year": r["foreign_myr"], "basis": "annual",
                             "audience": "international", "source_url": url, "source": "easyuni_my"},
                "notes": (f"easyuni.my course fee: foreign MYR {r['foreign_myr']:,.0f}/year "
                          f"({url}); total = per-year x {r['years']:.2f} years. "
                          f"Converted at {USD_MYR_RATE}."),
            }
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"   applied {applied}")


if __name__ == "__main__":
    main()
