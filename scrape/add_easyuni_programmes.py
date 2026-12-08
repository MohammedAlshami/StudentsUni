#!/usr/bin/env python3
"""Add unmatched easyuni.my course-page programmes to content/ and the DB.

Requires `npm run content pull` to have created ./content first.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONTENT = os.path.join(ROOT, "content")
sys.path.insert(0, HERE)
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402

HUMAN = {
    "foundation": "Pre-University/Foundation Studies",
    "diploma": "Diploma",
    "bachelor": "Bachelor's Degree",
    "master": "Masters Degree",
    "doctor": "Doctoral Degree (Ph.D)",
    "certificate": "Certificate",
}


def slugify(s: str) -> str:
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:180]


def level_of(name: str) -> str:
    n = name.lower()
    if re.search(r"foundation|pre-u", n):
        return "foundation"
    if "diploma" in n:
        return "diploma"
    if re.search(r"doctor|ph\.?d", n):
        return "doctor"
    if re.search(r"master|mba|msc|m\.sc|ma\b", n):
        return "master"
    if "certificate" in n:
        return "certificate"
    return "bachelor"


def folder_for(slug: str, cat: str) -> str:
    dirs = [os.path.basename(p) for p in glob.glob(os.path.join(CONTENT, "universities", slug, "*")) if os.path.isdir(p)]
    pats = {
        "foundation": ["foundation", "pre-university", "pre-u"],
        "diploma": ["diploma"],
        "bachelor": ["bachelor", "undergraduate"],
        "master": ["master", "postgraduate"],
        "doctor": ["doctor", "phd", "doctorate"],
        "certificate": ["certificate", "cert"],
    }[cat]
    for d in dirs:
        low = d.lower()
        if any(p in low for p in pats):
            return d
    return {"foundation": "pre-university", "diploma": "diploma", "bachelor": "bachelors-degree",
            "master": "masters-degree", "doctor": "doctoral-degree", "certificate": "certificate"}[cat]


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    added = 0
    for path in sorted(glob.glob(os.path.join(HERE, "_batches", "batch-20", "easyuni_my_courses", "*.json"))):
        slug = os.path.basename(path)[:-5]
        rows = json.load(open(path))
        if not rows:
            continue
        offs = list(db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}))
        names = [((o.get("detail") or {}).get("program_name") or "") for o in offs]
        existing = {o["_id"] for o in offs}
        uni_dir = os.path.join(CONTENT, "universities", slug)
        if not os.path.isdir(uni_dir):
            continue
        info = json.load(open(os.path.join(uni_dir, "info.json")))
        for r in rows:
            if not r.get("foreign_myr") or not r.get("program"):
                continue
            if max((score_strict(r["program"], n) for n in names if n), default=0) >= 0.8:
                continue
            cat = level_of(r["program"])
            folder = folder_for(slug, cat)
            program_slug = slugify(r["program"])
            oid = f"{slug}/{folder}/{program_slug}"
            if oid in existing:
                continue
            fees = {
                "currency": "USD", "total": round(usd_from_myr(r["foreign_myr"]), 2),
                "per_year": None, "audience": "international", "verified": False,
                "estimated": True, "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                "original": {"currency": "MYR", "amount": r["foreign_myr"], "basis": "total",
                             "audience": "international", "source_url": r["source_url"],
                             "source": "easyuni_my_course"},
                "notes": f"easyuni.my course page: foreign total MYR {r['foreign_myr']:,.0f}.",
            }
            detail = {
                "university": info.get("name") or slug, "university_slug": slug,
                "level": HUMAN[cat], "program_name": r["program"], "field": None,
                "slug": program_slug, "duration": r.get("duration"),
                "mode": "Full-time",
                "intakes": [x.strip() for x in (r.get("intakes") or "").split(",") if x.strip()],
                "fees": fees,
                "requirements": ({"academic_requirement": r["requirements"], "source_url": r["source_url"]}
                                 if r.get("requirements") else None),
                "accreditation": ({"mqa_code": r["mqa"], "awarding_country": "Malaysia", "source": r["source_url"]}
                                  if r.get("mqa") else None),
                "sources": [{"url": r["source_url"], "publisher": "easyuni.my", "fetched_at": "2026-11-30"}],
                "confidence": "medium", "last_updated": "2026-11-30",
            }
            ldir = os.path.join(uni_dir, folder)
            os.makedirs(ldir, exist_ok=True)
            with open(os.path.join(ldir, program_slug + ".json"), "w", encoding="utf-8") as fh:
                json.dump(detail, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
            idx_path = os.path.join(ldir, "index.json")
            if os.path.exists(idx_path):
                idx = json.load(open(idx_path))
                if isinstance(idx, list):
                    slugs = [e if isinstance(e, str) else (e.get("slug") or "") for e in idx]
                    if program_slug not in slugs:
                        idx.append(program_slug)
                else:
                    progs = idx.get("programs") or []
                    if program_slug not in progs:
                        progs.append(program_slug)
                    idx["programs"] = progs
                    idx["program_count"] = len(progs)
                    idx.setdefault("level", HUMAN[cat])
            else:
                idx = {"level": HUMAN[cat], "program_count": 1, "programs": [program_slug]}
            with open(idx_path, "w", encoding="utf-8") as fh:
                json.dump(idx, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
            db.offerings.update_one({"_id": oid}, {"$set": {"_id": oid, "entry": program_slug,
                                                           "detail": detail}}, upsert=True)
            added += 1
            print("ADD", oid, "|", r["program"][:55], "|", r["foreign_myr"])
    print("added programmes", added)


if __name__ == "__main__":
    main()
