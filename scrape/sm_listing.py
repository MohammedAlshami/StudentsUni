#!/usr/bin/env python3
"""Parse StudyMalaysia course-listing pages, which expose local/international
fees even when the individual course pages do not."""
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

SM = {
    "pu": "pugsom", "berjaya": "buch", "aeu": "aeu", "unirazak": "unirazak",
    "cityu": "city", "southern": "southern", "mediu": "mediu", "luct": "luct",
}
NAME_START = re.compile(r"(?:Bachelor|Master|Doctor|Diploma|Foundation|Postgraduate|Certificate|Advanced|Ph\.?D)", re.I)
BLOCK = re.compile(
    r"Duration\s+(?P<dur>.{2,80}?)\s+Study mode\s+(?P<mode>.{2,70}?)\s+MQA Code\s+(?P<mqa>[A-Z0-9/().\-]+)\s+"
    r"Local student fees\s+(?P<local>[0-9][0-9,\.]*)\s+per course\s+"
    r"International student fees\s+(?P<intl>[0-9][0-9,\.]*|Contact institution)\s+per course", re.I)


def parse(html: str, url: str) -> list[dict]:
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    text = re.sub(r"\s+", " ", s.get_text(" ").replace("\xa0", " "))
    rows = []
    for m in BLOCK.finditer(text):
        pre = text[max(0, m.start() - 220):m.start()]
        cands = NAME_START.findall(pre)
        starts = [x.start() for x in NAME_START.finditer(pre)]
        name = pre[starts[-1]:].strip() if starts else ""
        name = re.sub(r"^(?:Bachelor's|Master's|Doctorate)\s+Degree\s+Level\s+", "", name, flags=re.I)
        if len(name) < 4:
            continue
        local = float(m.group("local").replace(",", ""))
        intl_raw = m.group("intl")
        intl = None if not intl_raw or "contact" in intl_raw.lower() else float(intl_raw.replace(",", ""))
        rows.append({
            "program": name, "duration": m.group("dur"), "mode": m.group("mode"),
            "mqa": m.group("mqa"), "local_myr": local, "international_myr": intl,
            "source": "studymalaysia_listing", "source_url": url,
        })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "sm_listing")
    os.makedirs(outdir, exist_ok=True)

    for slug in args.slugs:
        sm = SM.get(slug)
        if not sm:
            print(slug, "no listing slug")
            continue
        url = f"https://studymalaysia.com/edu/{sm}/courses/"
        html = get(url)
        rows = parse(html, url) if html else []
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"== {slug}: {len(rows)} listing rows")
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
            r = min(cand, key=lambda x: (x["international_myr"] or 1e12))
            if r["international_myr"]:
                usd = usd_from_myr(r["international_myr"]); aud = "international"; amt = r["international_myr"]; cur = "MYR"
            else:
                usd = usd_from_myr(r["local_myr"]); aud = "local"; amt = r["local_myr"]; cur = "MYR"
            fees = {
                "currency": "USD", "total": round(usd, 2), "per_year": None,
                "audience": aud, "verified": False, "estimated": True,
                "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                "original": {"currency": cur, "amount": amt, "basis": "total",
                             "audience": aud, "source_url": url, "source": "studymalaysia_listing"},
                "notes": f"StudyMalaysia listing page: {aud} programme fee RM {amt:,.0f} ({url}). Converted at {USD_MYR_RATE}.",
            }
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"   applied {applied}")


if __name__ == "__main__":
    main()
