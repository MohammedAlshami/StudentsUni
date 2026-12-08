#!/usr/bin/env python3
"""Scrape programme fee tables from the reference sites (Abeer, IEI, Your-Uni,
Pioneer, Omni) and apply them to DB offerings.

    python3 scrape/reference_fees.py --apply segi mahsa sunway help

Rows are third-party data: a fee is marked verified only when two independent
sites agree within 5%, or when an official source is already present.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "map"))
import uni_scrape as u  # noqa: E402
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402
from normalize import best_name_match  # noqa: E402

SITES = ["abeer", "youruni", "iei", "pioneer4ss", "omni"]


def best_page(uni: dict, site: str) -> str | None:
    names = [n for n in (uni.get("aliases") or [uni.get("name", "")]) if n]
    best, burl = 0.0, None
    for url in u.candidate_pages(site):
        dec = unquote(url).replace("-", " ").replace("/", " ")
        sc, _ = best_name_match([dec], names)
        if sc > best:
            best, burl = sc, url
    return burl if best >= 0.62 else None


NUM = re.compile(r"([0-9][0-9,]*(?:\.[0-9]+)?)")


def cell_fee(text: str) -> tuple[float | None, str | None, str | None]:
    low = text.lower()
    m = NUM.search(text.replace("\xa0", " "))
    if not m:
        return None, None, None
    val = float(m.group(1).replace(",", ""))
    if "$" in text or "دولار" in text or "usd" in low:
        return val, "USD", "total"
    if "rm" in low or "myr" in low or "رينغت" in text or "ماليزي" in text:
        basis = "annual" if re.search(r"سنوي|annual|per year|/year", text, re.I) else "total"
        return val, "MYR", basis
    return val, None, None


def parse_rows(page: dict, site: str) -> list[dict]:
    rows = []
    for t in page.get("tables", []):
        header = t.get("header") or []
        data = t.get("rows") or []
        if not data:
            continue
        fee_i = next((i for i, h in enumerate(header)
                      if re.search(r"رسوم|fee|tuition|cost", h, re.I)), None)
        dur_i = next((i for i, h in enumerate(header)
                      if re.search(r"مدة|duration", h, re.I)), None)
        program_i = next((i for i, h in enumerate(header)
                          if re.search(r"تخصص|برنامج|program|course", h, re.I)), 0)
        if fee_i is None and len(header) >= 3:
            fee_i = len(header) - 1
        if fee_i is None:
            continue
        fee_header = header[fee_i] if fee_i < len(header) else ""
        header_basis = "annual" if re.search(r"سنوي|annual|per year|/year", fee_header, re.I) else None
        for cells in data:
            if fee_i >= len(cells) or program_i >= len(cells):
                continue
            program = cells[program_i].strip()
            if not program or len(program) < 3:
                continue
            val, cur, basis = cell_fee(cells[fee_i])
            if not val:
                continue
            # Prefer the English half / parenthesised label of bilingual names.
            if re.search(r"\(([^()]*[A-Za-z][^()]*)\)", program):
                inner = re.findall(r"\(([^()]*[A-Za-z][^()]*)\)", program)[-1].strip()
                program = inner
            elif "/" in program:
                program = program.split("/")[-1].strip()
            rows.append({
                "program": program,
                "duration": cells[dur_i] if dur_i is not None and dur_i < len(cells) else None,
                "value": val, "currency": cur or "MYR",
                "basis": header_basis or basis or "total",
                "source": f"reference_{site}",
                "source_url": page["url"],
            })
    return rows


def collect(uni: dict) -> list[dict]:
    rows = []
    for site in SITES:
        url = best_page(uni, site)
        if not url:
            continue
        page = u.extract(url)
        if page:
            rows.extend(parse_rows(page, site))
    # dedupe identical rows
    seen, out = set(), []
    for r in rows:
        k = (r["program"].lower(), r["value"], r["currency"], r["source"])
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()

    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "reference")
    os.makedirs(outdir, exist_ok=True)

    for slug in args.slugs:
        doc = db.universities.find_one({"_id": slug})
        if not doc:
            continue
        info = doc.get("info") or {}
        uni = {"name": info.get("name") or slug,
               "aliases": [info.get("name") or "", slug.replace("-", " "),
                           info.get("abbreviation") or ""]}
        rows = collect(uni)
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"),
                  ensure_ascii=False, indent=1)
        print(f"== {slug}: {len(rows)} reference fee rows")
        if not args.apply or not rows:
            continue

        offs = list(db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}))
        applied = 0
        for o in offs:
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            name = d.get("program_name")
            if not name:
                continue
            def rscore(r):
                sc = score_strict(name, r["program"])
                p = (r["program"] or "").strip()
                if sc < 0.75 and 2 <= len(p) <= 6 and p.isupper() and re.search(r"\b" + re.escape(p) + r"\b", name, re.I):
                    sc = 0.9
                return sc
            matched = [r for r in rows if rscore(r) >= 0.75]
            if not matched:
                continue
            # international observations
            intl = []
            for r in matched:
                v = r["value"] if r["currency"] == "USD" else usd_from_myr(r["value"])
                intl.append((v, r))
            intl.sort(key=lambda x: x[0])
            usd, best = intl[0]
            agree = [x for x in intl[1:] if abs(x[0] - usd) / usd <= 0.05
                     and x[1]["source"] != best["source"]]
            existing = d.get("fees") or {}
            if existing.get("verified") is True and not agree:
                continue
            fees = {
                "currency": "USD",
                "total": round(usd, 2),
                "per_year": None,
                "audience": "international",
                "verified": bool(agree),
                "estimated": not bool(agree),
                "rate": USD_MYR_RATE,
                "rate_date": RATE_DATE,
                "original": {
                    "currency": best["currency"], "amount": best["value"],
                    "basis": best.get("basis", "total"),
                    "source_url": best["source_url"], "source": best["source"],
                    "audience": "international",
                },
                "notes": (f"Third-party fee {best['value']} {best['currency']} from "
                          f"{best['source']} ({best['source_url']})"
                          + ("; confirmed by " + ", ".join(x[1]["source"] for x in agree) if agree else "")
                          + f". Converted at {USD_MYR_RATE} ({RATE_DATE})."),
            }
            db.offerings.update_one(
                {"_id": o["_id"]},
                {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"},
                 "$addToSet": {"detail.sources": {"url": best["source_url"],
                                                  "publisher": best["source"],
                                                  "fetched_at": "2026-11-30"}}})
            applied += 1
        print(f"   applied {applied} fees")


if __name__ == "__main__":
    main()
