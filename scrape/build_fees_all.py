#!/usr/bin/env python3
"""Generic fee-candidate builder for any batch.

Sources, in priority order:
  * official fee tables / pages already fetched by uni_scrape (raw/official/<slug>/)
  * UniEnrol per-university fee articles (when mapped)
  * StudyMalaysia's fee block (consumed directly by enrich_batch)

Output: scrape/_batches/batch-XX/fees/<slug>.json
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import (get, num, parse_fee_table, parse_swinburne_course,  # noqa: E402
                         parse_unienrol)
from match import score  # noqa: E402


def rows_from_tables(data: dict) -> list[dict]:
    """Convert any table on an official page into fee rows."""
    out = []
    for t in data.get("tables", []):
        head = [h.lower() for h in (t.get("header") or [])]
        rows_in = t.get("rows", [])
        if not rows_in:
            continue
        # Locate columns.
        def find(*words):
            for i, h in enumerate(head):
                if any(w in h for w in words):
                    return i
            return None
        name_i = find("programme", "program", "course")
        local_i = find("local", "malaysian")
        intl_i = find("international", "foreign")
        if name_i is None and len(head) >= 3 and len(rows_in[0]) >= 3:
            # rowspan'd header: assume programme | local | international
            name_i, local_i, intl_i = 0, 1, 2
        if name_i is None or (local_i is None and intl_i is None):
            continue
        for cells in rows_in:
            if name_i >= len(cells) or not cells[name_i]:
                continue
            name = cells[name_i].strip()
            if len(name) < 3 or re.fullmatch(r"[0-9.,]+", name):
                continue
            out.append({
                "program": name,
                "local_myr": num(cells[local_i]) if local_i is not None and local_i < len(cells) else None,
                "international_myr": num(cells[intl_i]) if intl_i is not None and intl_i < len(cells) else None,
                "basis": "total",
                "source_url": data.get("url"),
                "source": "official_fee_table",
            })
    return out


FEE_PATTERNS = [
    # UNITAR: RM 48,000.00 Total tuition fee Local Student
    (r"(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*Total tuition fee\s*(Local|International)\s*Student", "labelled"),
    # Swinburne: Malaysian students RM43,380 (total)
    (r"(Malaysian|International)\s+students?\s*(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*\((total|annual)\)", "students"),
    # Generic: Programme Name ... Tuition Fee: RM 45,000
    (r"(?:Tuition|Course|Programme)\s+Fee[s]?\s*[:\-]?\s*(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)", "generic"),
]


def rows_from_text(data: dict) -> list[dict]:
    text = data.get("text") or ""
    title = data.get("title") or ""
    out = []
    # labelled (UNITAR style)
    local = intl = None
    for m in re.finditer(FEE_PATTERNS[0][0], text, re.I):
        aud = m.group(2).lower()
        if aud == "local" and local is None:
            local = num(m.group(1))
        elif aud == "international" and intl is None:
            intl = num(m.group(1))
    if local or intl:
        out.append({"program": title, "local_myr": local, "international_myr": intl,
                    "basis": "total", "source_url": data.get("url"),
                    "source": "official_course_page"})
        return out
    # Swinburne style
    l = i = None
    basis = "total"
    for m in re.finditer(FEE_PATTERNS[1][0], text, re.I):
        aud = m.group(1).lower()
        val = num(m.group(2))
        basis = m.group(3).lower()
        if aud == "malaysian" and l is None:
            l = val
        elif aud == "international" and i is None:
            i = val
    if l or i:
        out.append({"program": title, "local_myr": l, "international_myr": i,
                    "basis": basis, "source_url": data.get("url"),
                    "source": "official_course_page"})
        return out
    # generic single figure
    m = re.search(FEE_PATTERNS[2][0], text, re.I)
    if m:
        out.append({"program": title, "local_myr": None,
                    "international_myr": num(m.group(1)), "basis": "total",
                    "source_url": data.get("url"), "source": "official_fee_table"})
    return out


def main() -> None:
    batch = sys.argv[1]
    slugs = sys.argv[2:]
    base = os.path.join(HERE, "_batches", f"batch-{batch}")
    fee_dir = os.path.join(base, "fees")
    os.makedirs(fee_dir, exist_ok=True)
    articles = {}
    ap = os.path.join(HERE, "_batches", "unienrol_articles.json")
    if os.path.exists(ap):
        articles = json.load(open(ap))

    for slug in slugs:
        rows: list[dict] = []
        # Official pages already fetched.
        for path in glob.glob(os.path.join(base, "raw", "official", slug, "*.json")):
            try:
                data = json.load(open(path))
            except Exception:
                continue
            rows.extend(rows_from_tables(data))
            rows.extend(rows_from_text(data))
        # UniEnrol article.
        if articles.get(slug):
            html = get(articles[slug])
            if html:
                for r in parse_unienrol(html, articles[slug]):
                    r["source"] = "unienrol_article"
                    rows.append(r)
        # Dedupe.
        seen, uniq = set(), []
        for r in rows:
            key = (r.get("program"), r.get("source"), r.get("source_url"))
            if key in seen:
                continue
            seen.add(key)
            uniq.append(r)
        json.dump(uniq, open(os.path.join(fee_dir, f"{slug}.json"), "w"),
                  ensure_ascii=False, indent=1)
        print(f"{slug}: {len(uniq)} fee rows")


if __name__ == "__main__":
    main()
