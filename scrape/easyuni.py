#!/usr/bin/env python3
"""Scrape EasyUni per-course fee tables (foreign-student total in MYR)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import get, num, USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402

UNIS = {
    "msu": "management-science-university-msu-218",
    "cityu": "city-university-malaysia-10212",
    "help": "help-university-19",
    "klust": "kuala-lumpur-university-of-science-and-infrastructure-klust-209",
    "mahsa": "mahsa-university-213",
    "unmc": "university-of-nottingham-malaysia-9990",
    "luct": "limkokwing-university-of-creative-technology-212",
    "unirazak": "universiti-tun-abdul-razak-unirazak-274",
    "pu": "perdana-university-10242",
}


def course_links(base: str) -> list[str]:
    html = get(f"https://www.easyuni.com/malaysia/{base}/courses/")
    if not html:
        return []
    out = sorted(set(re.findall(r'href="(/malaysia/' + re.escape(base) + r'/[a-z0-9\-]+-\d+/)"', html)))
    return ["https://www.easyuni.com" + u for u in out]


def parse_course(url: str) -> dict | None:
    html = get(url)
    if not html:
        return None
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html, "lxml")
    h1 = s.find("h1")
    name = re.sub(r"\s+", " ", h1.get_text(" ")).strip() if h1 else None
    if not name:
        return None
    fee = None
    duration = None
    detail = {}
    for t in s.find_all("table"):
        rows = [[c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])] for tr in t.find_all("tr")]
        rows = [r for r in rows if any(r)]
        for r in rows:
            if len(r) == 2:
                detail.setdefault(r[0].lower(), r[1])
            if len(r) == 3 and r[0].lower().startswith("tuition fee"):
                fee = num(r[2])
        if fee:
            break
    duration = detail.get("duration")
    return {"program": name, "fee_myr": fee, "duration": duration,
            "intakes": detail.get("intakes"), "source_url": url}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "easyuni")
    os.makedirs(outdir, exist_ok=True)

    for slug in args.slugs:
        base = UNIS.get(slug)
        if not base:
            continue
        links = course_links(base)
        rows = [r for r in (parse_course(u) for u in links[:120]) if r and r.get("fee_myr")]
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"== {slug}: {len(links)} courses, {len(rows)} with fee")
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
            r = min(cand, key=lambda x: x["fee_myr"])
            fees = {
                "currency": "USD", "total": round(usd_from_myr(r["fee_myr"]), 2),
                "per_year": None, "audience": "international", "verified": False,
                "estimated": True, "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                "original": {"currency": "MYR", "amount": r["fee_myr"], "basis": "total",
                             "audience": "international", "source_url": r["source_url"],
                             "source": "easyuni"},
                "notes": f"EasyUni course page: foreign-student total MYR {r['fee_myr']:,.0f} "
                         f"({r['source_url']}). Converted at {USD_MYR_RATE}.",
            }
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"   applied {applied}")


if __name__ == "__main__":
    main()
