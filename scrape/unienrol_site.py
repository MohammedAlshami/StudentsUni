#!/usr/bin/env python3
"""Scrape Uni Enrol per-university course cards (fees, duration, intakes).

Uni Enrol renders each course card with `Fee / year  MY  from RM X`. The fee is
the local-student indicative rate, so it is stored with `audience: "local"`.

    python3 scrape/unienrol_site.py --apply segi mahsa aimst
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import level_of, score_strict  # noqa: E402

UNIS = {
    "segi": "https://unienrol.com/study-malaysia/segi-university-and-colleges",
    "mahsa": "https://unienrol.com/study-malaysia/mahsa-university",
    "aimst": "https://unienrol.com/study-malaysia/aimst-university",
    "imu": "https://unienrol.com/study-malaysia/imu-university",
    "monash": "https://unienrol.com/study-malaysia/monash-university-malaysia",
    "unmc": "https://unienrol.com/study-malaysia/university-of-nottingham-malaysia",
    "curtin": "https://unienrol.com/study-malaysia/curtin-university-malaysia",
    "fcuc": "https://unienrol.com/study-malaysia/first-city-university-college",
    "help": "https://unienrol.com/study-malaysia/help-university-and-academy",
    "sunway": "https://unienrol.com/study-malaysia/sunway-university-and-colleges",
    "taylors": "https://unienrol.com/study-malaysia/taylors-university",
    "mmu": "https://unienrol.com/study-malaysia/multimedia-university-mmu",
    "cityu": "https://unienrol.com/study-malaysia/city-university-malaysia",
    "nilai": "https://unienrol.com/study-malaysia/nilai-university",
    "unitar": "https://unienrol.com/study-malaysia/unitar-international-university-unitar",
    "utp": "https://unienrol.com/study-malaysia/universiti-teknologi-petronas-utp",
    "uniten": "https://unienrol.com/study-malaysia/universiti-tenaga-nasional-uniten",
    "uoc": "https://unienrol.com/study-malaysia/university-of-cyberjaya-uoc",
    "hcuc": "https://unienrol.com/study-malaysia/han-chiang-university-college-of-communication",
}

JS = r"""
() => {
  const lines = document.body.innerText.split('\n').map(s => s.trim()).filter(Boolean);
  const out = [];
  for (let i = 0; i < lines.length; i++) {
    if (lines[i] === 'Fee / year' && lines[i+1] === 'MY' && /^from RM/.test(lines[i+2] || '')) {
      const b = lines.slice(Math.max(0, i-9), i);
      const fi = b.lastIndexOf('Favourite');
      const card = fi >= 0 ? b.slice(fi+1) : b.slice(-7);
      if (card.length >= 5) {
        out.push({name: card[0], field: card[1], campus: card[2], duration: card[3],
                  intakes: card[4], fee: lines[i+2]});
      }
    }
  }
  return out;
}
"""


SITEMAP = os.path.join(HERE, "_batches", "unienrol_unis.txt")


def field_urls(base: str) -> list[str]:
    if not os.path.exists(SITEMAP):
        return []
    out = []
    for line in open(SITEMAP):
        u = line.strip()
        if u.startswith(base + "/courses/"):
            out.append(u)
    return sorted(set(out))


def scrape_uni(browser, slug: str, base: str) -> list[dict]:
    page = browser.new_page(user_agent=("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                                        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"))
    try:
        page.goto(base, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_timeout(5000)
        fields = field_urls(base)
        if not fields:
            links = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
            fields = sorted({u.split("#")[0] for u in links
                             if "/courses/" in u and u.startswith(base)})
        rows, seen = [], set()
        for url in fields:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=90000)
                page.wait_for_timeout(1500)
                for c in page.evaluate(JS):
                    key = (c["name"] or "").lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    m = re.search(r"([0-9][0-9,]*(?:\.[0-9]+)?)", c["fee"])
                    if not m:
                        continue
                    rows.append({
                        "program": c["name"], "field": c["field"], "campus": c["campus"],
                        "duration": c["duration"], "intakes": c["intakes"],
                        "fee_myr": float(m.group(1).replace(",", "")),
                        "source": "unienrol_site", "source_url": url,
                    })
            except Exception:  # noqa: BLE001
                continue
        return rows
    finally:
        page.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-20", "unienrol")
    os.makedirs(outdir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for slug in args.slugs:
            base = UNIS.get(slug)
            if not base:
                print(slug, "no UniEnrol page")
                continue
            rows = scrape_uni(browser, slug, base)
            json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"),
                      ensure_ascii=False, indent=1)
            print(f"== {slug}: {len(rows)} course cards")
            if not args.apply or not rows:
                continue
            applied = 0
            for o in db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}):
                d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
                name = d.get("program_name")
                if not name:
                    continue
                cand = [r for r in rows if score_strict(name, r["program"]) >= 0.8]
                if d.get("accreditation") and False:
                    pass
                if not cand:
                    continue
                if (d.get("fees") or {}).get("total") is not None:
                    continue
                best = min(cand, key=lambda r: r["fee_myr"])
                yrs = None
                m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(?:year|yr)", best.get("duration") or "", re.I)
                if m:
                    yrs = float(m.group(1))
                per_year_usd = usd_from_myr(best["fee_myr"])
                total = round(per_year_usd * yrs, 2) if yrs else None
                fees = {
                    "currency": "USD", "total": total, "per_year": per_year_usd,
                    "audience": "local", "verified": False, "estimated": True,
                    "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                    "original": {"currency": "MYR", "per_year": best["fee_myr"],
                                 "basis": "annual", "audience": "local",
                                 "source_url": best["source_url"], "source": "unienrol_site"},
                    "notes": (f"Uni Enrol course card: local-student indicative fee from "
                              f"RM {best['fee_myr']:,.0f}/year ({best['source_url']}); "
                              f"total = per-year x {yrs or '?'} years. Converted at {USD_MYR_RATE}."),
                }
                db.offerings.update_one({"_id": o["_id"]},
                                        {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"}})
                applied += 1
            print(f"   applied {applied} local-fee rows")
        browser.close()


if __name__ == "__main__":
    main()
