#!/usr/bin/env python3
"""Scrape GoUni per-course pages for universities it covers.

GoUni exposes `Tuition RM X / year` (local indicative) plus duration and intakes.
    python3 scrape/gouni.py --apply aimst southern uoc fcuc
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402

BASE = "https://gouni.my"
UA = "curl/8.5.0"
S = requests.Session()
S.headers.update({"User-Agent": UA})


def get(url: str, timeout: int = 30) -> str | None:
    try:
        r = S.get(url, timeout=timeout)
        if r.status_code == 200:
            return r.text
    except Exception:  # noqa: BLE001
        pass
    return None


def text_of(html: str) -> str:
    s = BeautifulSoup(html, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    return re.sub(r"\s+", " ", s.get_text(" ").replace("\xa0", " "))


def parse_course(url: str, html: str) -> dict | None:
    t = text_of(html)
    s = BeautifulSoup(html, "lxml")
    h1 = s.find("h1")
    name = re.sub(r"\s+", " ", h1.get_text(" ")).strip() if h1 else None
    if not name:
        return None
    fee = None
    m = re.search(r"Tuition (?:RM|MYR)\s*([0-9][0-9,]*)\s*/\s*year", t, re.I)
    if m:
        fee = float(m.group(1).replace(",", ""))
    dur = None
    m = re.search(r"Duration\s*([0-9]+(?:\.[0-9]+)?)\s*(months?|years?)", t, re.I)
    if m:
        dur = float(m.group(1)) / 12 if m.group(2).lower().startswith("month") else float(m.group(1))
    intakes = []
    m = re.search(r"Intakes\s*(.{0,120})", t, re.I)
    if m:
        for mo in re.finditer(r"(January|February|March|April|May|June|July|August|September|October|November|December)", m.group(1), re.I):
            n = mo.group(0).capitalize()
            if n not in intakes:
                intakes.append(n)
    return {"program": name, "fee_myr": fee, "years": dur, "intakes": intakes, "source_url": url}


def uni_id(html: str) -> str | None:
    m = re.search(r"/courses/\?institution_id=(\d+)", html)
    return m.group(1) if m else None


def course_links(institution: str) -> list[str]:
    html = get(f"{BASE}/courses/?institution_id={institution}")
    if not html:
        return []
    s = BeautifulSoup(html, "lxml")
    out = set()
    for a in s.find_all("a", href=True):
        h = urljoin(BASE, a["href"])
        if re.match(r"https://gouni\.my/courses/[^/?]+/?$", h):
            out.add(h)
    return sorted(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()

    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "gouni")
    os.makedirs(outdir, exist_ok=True)

    # Match our slugs to GoUni university pages.
    xml = get(f"{BASE}/university-sitemap.xml") or ""
    pages = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)

    for slug in args.slugs:
        doc = db.universities.find_one({"_id": slug})
        info = (doc or {}).get("info") or {}
        name = info.get("name") or slug
        best, burl = 0.0, None
        for u in pages:
            slugpart = u.rstrip("/").split("/")[-1].replace("-", " ")
            sc = score_strict(name, slugpart) if name else 0
            if sc > best:
                best, burl = sc, u
        if not burl or best < 0.6:
            print(f"{slug}: no GoUni page (best {best:.2f})")
            continue
        html = get(burl)
        iid = uni_id(html or "")
        if not iid:
            print(f"{slug}: no institution id")
            continue
        links = course_links(iid)
        rows = []
        for url in links[:100]:
            h = get(url)
            if not h:
                continue
            rec = parse_course(url, h)
            if rec and rec.get("fee_myr"):
                rows.append(rec)
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"== {slug}: {burl} id={iid} courses={len(links)} withFee={len(rows)}")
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
            yrs = r.get("years")
            py = usd_from_myr(r["fee_myr"])
            total = round(py * yrs, 2) if yrs else None
            fees = {
                "currency": "USD", "total": total, "per_year": py,
                "audience": "local", "verified": False, "estimated": True,
                "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                "original": {"currency": "MYR", "per_year": r["fee_myr"], "basis": "annual",
                             "audience": "local", "source_url": r["source_url"], "source": "gouni"},
                "notes": f"GoUni course page: local indicative RM {r['fee_myr']:,.0f}/year "
                         f"({r['source_url']}); total x {yrs or '?'} years. Converted at {USD_MYR_RATE}.",
            }
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"   applied {applied}")


if __name__ == "__main__":
    main()
