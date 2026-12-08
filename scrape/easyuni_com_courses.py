#!/usr/bin/env python3
"""Scrape easyuni.my individual course pages (total foreign tuition, duration,
intakes) from the course sitemap."""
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
    "help": "help-university-19",
    "imu": "international-medical-university-imu-10211",
    "curtin": "curtin-university-malaysia-269",
    "mahsa": "mahsa-university-213",
}
SITEMAP = "/tmp/opencode/eucourses.xml"


def parse_page(url: str) -> dict | None:
    html = get(url)
    if not html:
        return None
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html, "lxml")
    h1 = s.find("h1")
    name = re.sub(r"\s+", " ", h1.get_text(" ")).strip() if h1 else None
    if not name:
        return None
    foreign = local = duration = intakes = None
    mqa = None
    for t in s.find_all("table"):
        rows = [[c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])] for tr in t.find_all("tr")]
        for r in rows:
            if len(r) == 3 and r[0].lower().startswith("tuition fee"):
                local = num(r[1]); foreign = num(r[2])
            if len(r) == 2:
                if r[0].lower() == "duration":
                    duration = r[1]
                if r[0].lower() == "intakes":
                    intakes = r[1]
                if "mqa" in r[0].lower() or "reference" in r[0].lower():
                    mqa = r[1]
    for t in s(["script", "style"]):
        t.decompose()
    text = re.sub(r"\s+", " ", s.get_text(" ").replace("\xa0", " "))
    req = None
    m = re.search(r"Entry Requirements\s+(.{40,2000}?)\s+(?:Course Fees|Fees|Intakes|About|Why Study|Career|Accreditation|Location)", text, re.I)
    if m:
        req = m.group(1).strip()
    if not mqa:
        mm = re.search(r"MQA\s*/?\s*[A-Z]{0,3}\s*\d+", text)
        if mm:
            mqa = mm.group(0)
    return {"program": name, "foreign_myr": foreign, "local_myr": local,
            "duration": duration, "intakes": intakes, "mqa": mqa,
            "requirements": req, "source_url": url}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "easyuni_com_courses")
    os.makedirs(outdir, exist_ok=True)
    xml = open(SITEMAP, encoding="utf-8", errors="replace").read()
    urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)

    for slug in args.slugs:
        base = UNIS.get(slug)
        if not base:
            continue
        links = [u for u in urls if f"/malaysia/{base}/" in u]
        rows = [r for r in (parse_page(u) for u in links) if r and r.get("program")]
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"== {slug}: {len(links)} course pages, {len(rows)} with foreign fee")
        if not args.apply or not rows:
            continue
        applied = 0
        for o in db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            n = d.get("program_name")
            if not n:
                continue
            cand = [r for r in rows if score_strict(n, r["program"]) >= 0.8]
            if not cand:
                continue
            r = min(cand, key=lambda x: x["foreign_myr"])
            sets = {}
            if not d.get("requirements") and r.get("requirements"):
                sets["detail.requirements"] = {"academic_requirement": r["requirements"], "source_url": r["source_url"]}
            if r.get("mqa") and not (isinstance(d.get("accreditation"), dict) and d["accreditation"].get("mqa_code")):
                sets["detail.accreditation"] = {"mqa_code": r["mqa"], "awarding_country": "Malaysia", "source": r["source_url"]}
            if (d.get("fees") or {}).get("total") is None:
                usd = usd_from_myr(r["foreign_myr"])
                sets["detail.fees"] = {
                    "currency": "USD", "total": round(usd, 2), "per_year": None,
                    "audience": "international", "verified": False, "estimated": True,
                    "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                    "original": {"currency": "MYR", "amount": r["foreign_myr"],
                                 "basis": "total", "audience": "international",
                                 "source_url": r["source_url"], "source": "easyuni_com_course"},
                    "notes": f"easyuni.com course page: foreign total MYR {r['foreign_myr']:,.0f} "
                             f"({r['source_url']}). Converted at {USD_MYR_RATE}.",
                }
                applied += 1
            if not d.get("duration") and r.get("duration"):
                sets["detail.duration"] = r["duration"]
            if (not d.get("intakes")) and r.get("intakes"):
                sets["detail.intakes"] = [x.strip() for x in re.split(r",", r["intakes"]) if x.strip()]
            if sets:
                db.offerings.update_one({"_id": o["_id"]}, {"$set": sets})
        print(f"   applied {applied}")


if __name__ == "__main__":
    main()
