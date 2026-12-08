#!/usr/bin/env python3
"""Build fee candidates for one batch from UniEnrol articles, official tables and
official course pages. Output: scrape/_batches/batch-XX/fees/<slug>.json

Each candidate row:
  {program, local_myr?, international_myr?, international_usd?, source_url, source}
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from fee_extract import (get, num, parse_fee_table, parse_swinburne_course,  # noqa: E402
                         parse_unienrol)

BATCH = sys.argv[1] if len(sys.argv) > 1 else "02"
DIR = os.path.join(HERE, "_batches", f"batch-{BATCH}", "fees")
os.makedirs(DIR, exist_ok=True)


def slugify(s: str) -> str:
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def save(slug: str, rows: list[dict]) -> None:
    path = os.path.join(DIR, f"{slug}.json")
    if os.path.exists(path):
        rows = json.load(open(path)) + rows
    seen, uniq = set(), []
    for r in rows:
        key = (r.get("program"), r.get("source"), r.get("source_url"))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    json.dump(uniq, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"  {slug}: {len(uniq)} rows")


def unienrol(slug: str, url: str) -> None:
    html = get(url)
    if not html:
        print(f"  ! {slug}: failed {url}")
        return
    rows = parse_unienrol(html, url)
    for r in rows:
        r["source"] = "unienrol_article"
    save(slug, rows)


def official_table(slug: str, url: str) -> None:
    html = get(url)
    if not html:
        print(f"  ! {slug}: failed {url}")
        return
    rows = parse_fee_table(html, url)
    for r in rows:
        r["source"] = "official_fee_table"
    save(slug, rows)


def raw_tables(slug: str) -> None:
    """Reuse tables already extracted by uni_scrape into raw/official/."""
    import glob
    pattern = os.path.join(HERE, "_batches", f"batch-{BATCH}", "raw", "official", slug, "*fees*.json")
    rows = []
    for path in glob.glob(pattern):
        data = json.load(open(path))
        for t in data.get("tables", []):
            head = t.get("header") or []
            rows_in = t.get("rows", [])
            if not rows_in:
                continue
            if any(re.search(r"programme|program", h, re.I) for h in head):
                name_i = next(i for i, h in enumerate(head) if re.search(r"programme|program", h, re.I))
                local_i = next((i for i, h in enumerate(head) if re.search(r"local|malaysian", h, re.I)), None)
                intl_i = next((i for i, h in enumerate(head) if re.search(r"international", h, re.I)), None)
            elif len(head) >= 3 and rows_in[0] and len(rows_in[0]) >= 3:
                # UM-Wales follow-on tables: programme | local | international
                name_i, local_i, intl_i = 0, 1, 2
            else:
                continue
            for cells in rows_in:
                if name_i >= len(cells) or not cells[name_i]:
                    continue
                rows.append({
                    "program": cells[name_i],
                    "local_myr": num(cells[local_i]) if local_i is not None and local_i < len(cells) else None,
                    "international_myr": num(cells[intl_i]) if intl_i is not None and intl_i < len(cells) else None,
                    "source_url": data.get("url"),
                    "source": "official_fee_table",
                })
    save(slug, rows)


def swinburne(slug: str, base: str) -> None:
    sm = json.load(open(os.path.join(HERE, "_batches", f"batch-{BATCH}", "studymalaysia", f"{slug}.json")))
    rows, seen = [], set()
    for rec in sm:
        title = rec["title"]
        key = title.lower()
        if key in seen:
            continue
        seen.add(key)
        cands = [f"{base}/courses/{slugify(title)}.php", f"{base}/courses/{slugify(title)}"]
        # Extra guesses for honours wording.
        s = slugify(title).replace("-honours", "-honours")
        cands += [f"{base}/courses/{s}-honours.php", f"{base}/courses/{s}-hons.php"]
        parsed = None
        for url in dict.fromkeys(cands):
            html = get(url)
            if not html:
                continue
            parsed = parse_swinburne_course(html, url)
            if parsed:
                break
        if parsed:
            parsed["source"] = "official_course_page"
            rows.append(parsed)
    save(slug, rows)


def unitar_official(slug: str) -> None:
    """Parse UNITAR's own programme pages: RM x Total tuition fee <audience> Student."""
    from programme_extract import programme_links
    links = programme_links("https://www.unitar.my/programmes/")
    rows = []
    for url in links:
        html = get(url)
        if not html:
            continue
        soup = __import__("bs4").BeautifulSoup(html, "lxml")
        h1 = soup.find("h1")
        name = re.sub(r"\s+", " ", h1.get_text(" ")).strip() if h1 else None
        if not name:
            continue
        text = re.sub(r"\s+", " ", soup.get_text(" ").replace("\xa0", " "))
        local = intl = None
        m = re.search(r"(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*Total tuition fee\s*Local\s*Student", text, re.I)
        if m:
            local = num(m.group(1))
        m = re.search(r"(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*Total tuition fee\s*International\s*Student", text, re.I)
        if m:
            intl = num(m.group(1))
        if local is None and intl is None:
            continue
        rows.append({
            "program": name,
            "local_myr": local,
            "international_myr": intl,
            "basis": "total",
            "source_url": url,
            "source": "official_course_page",
        })
    save(slug, rows)


if __name__ == "__main__":
    print(f"batch-{BATCH} fee candidates")
    if BATCH == "02":
        unienrol("qiu", "https://articles.unienrol.com/quest-international-university-fees-courses/")
        unienrol("unitar", "https://articles.unienrol.com/unitar-fees-courses/")
        unitar_official("unitar")
        raw_tables("um-wales")
        swinburne("swinburne", "https://www.swinburne.edu.my")
