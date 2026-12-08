#!/usr/bin/env python3
"""Build per-university academic-calendar/intake records from official pages
already fetched by uni_scrape.

    python3 scrape/build_calendars.py 05 dhu fcuc gmi-ucas gnu

Writes/merges scrape/_batches/batch-XX/calendar.json consumed by enrich_batch.
Only facts present on the page are stored; the page excerpt stays as evidence.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]
MONTH_RE = re.compile("|".join(MONTHS), re.I)
DATE_RE = re.compile(
    r"\b(?:\d{1,2}[-/ ])?(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
    r"(?:[-/ ]\d{1,2})?,?\s*\d{4}\b", re.I)


def main() -> None:
    batch = sys.argv[1]
    slugs = sys.argv[2:]
    base = os.path.join(HERE, "_batches", f"batch-{batch}")
    path = os.path.join(base, "calendar.json")
    cal = json.load(open(path)) if os.path.exists(path) else {}

    for slug in slugs:
        best = None
        for f in glob.glob(os.path.join(base, "raw", "official", slug, "*.json")):
            try:
                d = json.load(open(f))
            except Exception:
                continue
            low = (d.get("url", "") + " " + d.get("title", "")).lower()
            if not re.search(r"calendar|kalendar|intake|semester|term", low):
                continue
            text = d.get("text", "")
            months = []
            for m in MONTH_RE.finditer(text):
                name = m.group(0).capitalize()
                if name not in months:
                    months.append(name)
            dates = list(dict.fromkeys(x.strip() for x in DATE_RE.findall(text)))[:8]
            excerpt = None
            key = re.search(r"(academic calendar|intakes?|semester)", text, re.I)
            if key:
                excerpt = text[max(0, key.start() - 80):key.start() + 500]
            cand = {
                "source_url": d.get("url"),
                "checked_at": d.get("fetched_at"),
                "intakes": months,
                "dates": dates,
                "notes": (excerpt or text[:400]).strip(),
            }
            # Prefer a page that actually mentions a calendar.
            if best is None or ("calendar" in low and "calendar" not in best["source_url"].lower()):
                best = cand
        if best and (best["intakes"] or best["dates"]):
            cal[slug] = best
            print(f"{slug}: {best['source_url']} months={len(best['intakes'])} dates={len(best['dates'])}")

    json.dump(cal, open(path, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
