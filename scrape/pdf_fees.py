#!/usr/bin/env python3
"""Extract programme fees from official PDF fee schedules / prospectuses.

    python3 scrape/pdf_fees.py --apply aimst fcuc aeu luct

Downloads PDFs linked from the university site, converts them with pdftotext and
pairs programme names with RM amounts. Rows are stored for review and applied
with the same strict name matching as the other fee sources.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from official_programmes import fetch, sitemap_urls  # noqa: E402
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402

PDF_HINT = re.compile(r"(fee|tuition|yuran|prospectus|brochure|programme|program)", re.I)
MONEY = re.compile(r"(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)", re.I)


def pdf_urls(base: str) -> list[str]:
    urls = []
    for u in sitemap_urls(base):
        if ".pdf" in u.lower() and PDF_HINT.search(u):
            urls.append(u)
    # Also scan programme/fee pages for PDF links.
    for u in sitemap_urls(base):
        if re.search(r"fee|tuition|prospectus|download", u, re.I):
            html = fetch(u)
            if html:
                urls.extend(re.findall(r'href="([^"]+\.pdf)"', html, re.I))
    out = []
    for u in urls:
        if u.startswith("/"):
            u = base.rstrip("/") + u
        if u.startswith("http") and u not in out:
            out.append(u)
    return out[:8]


def pdf_text(url: str) -> str | None:
    try:
        r = subprocess.run(["curl", "-sL", "-m", "60", "-A", "curl/8.5.0", url],
                           capture_output=True, timeout=70)
        if r.returncode != 0 or not r.stdout:
            return None
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as fh:
            fh.write(r.stdout)
            path = fh.name
        out = subprocess.run(["pdftotext", "-layout", path, "-"],
                             capture_output=True, timeout=60)
        os.unlink(path)
        return out.stdout.decode("utf-8", "replace") or None
    except Exception:  # noqa: BLE001
        return None


def parse_pdf(text: str, url: str) -> list[dict]:
    rows = []
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.splitlines()]
    for i, line in enumerate(lines):
        m = MONEY.search(line)
        if not m:
            continue
        name = line[:m.start()].strip(" .|-:\t")
        # If the line starts with the amount, use the previous line as the name.
        if len(name) < 4 and i > 0:
            name = lines[i - 1]
        if not (4 <= len(name) <= 120):
            continue
        if re.search(r"(total|registration|application|deposit|insurance|visa|hostel|misc)", name, re.I):
            continue
        val = float(m.group(1).replace(",", ""))
        if val < 1000:  # likely a fee component, not a programme total
            continue
        basis = "annual" if re.search(r"per year|per annum|annual|/year|yearly", line, re.I) else "total"
        rows.append({"program": name, "value": val, "currency": "MYR", "basis": basis,
                     "source": "official_pdf", "source_url": url})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()

    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "pdf")
    os.makedirs(outdir, exist_ok=True)

    for slug in args.slugs:
        doc = db.universities.find_one({"_id": slug})
        base = ((doc or {}).get("info") or {}).get("website") or ""
        if not base.startswith("http"):
            continue
        rows = []
        for url in pdf_urls(base):
            txt = pdf_text(url)
            if txt:
                rows.extend(parse_pdf(txt, url))
        # dedupe by programme+value
        seen, uniq = set(), []
        for r in rows:
            k = (r["program"].lower(), r["value"])
            if k in seen:
                continue
            seen.add(k)
            uniq.append(r)
        json.dump(uniq, open(os.path.join(outdir, f"{slug}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"== {slug}: {len(uniq)} PDF fee rows")
        if not args.apply or not uniq:
            continue
        applied = 0
        for o in db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            name = d.get("program_name")
            if not name:
                continue
            cand = [r for r in uniq if score_strict(name, r["program"]) >= 0.8]
            if not cand:
                continue
            best = min(cand, key=lambda r: r["value"])
            usd = usd_from_myr(best["value"])
            existing = d.get("fees") or {}
            if existing.get("verified") is True:
                continue
            fees = {
                "currency": "USD", "total": round(usd, 2), "per_year": None,
                "audience": "international", "verified": False, "estimated": True,
                "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                "original": {"currency": "MYR", "amount": best["value"],
                             "basis": best.get("basis", "total"),
                             "source_url": best["source_url"], "source": "official_pdf",
                             "audience": "international"},
                "notes": f"Official PDF fee schedule: {best['value']} MYR, {best.get('basis','total')} "
                         f"({best['source_url']}). Converted at {USD_MYR_RATE} ({RATE_DATE}).",
            }
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"   applied {applied}")


if __name__ == "__main__":
    main()
