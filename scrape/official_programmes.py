#!/usr/bin/env python3
"""Scrape programme details from official university sites for institutions that
StudyMalaysia does not list.

Writes records in the same shape as studymalaysia/<slug>.json so enrich_batch
can consume them unchanged.

    python3 scrape/official_programmes.py --batch 20 pu unimel unishams
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from programme_extract import extract_programme  # noqa: E402

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA})

PROG_HINT = re.compile(
    r"/(programmes?|programs?|courses?|degrees?|undergraduate|postgraduate|"
    r"bachelor|master|diploma|foundation|phd|doctor)", re.I)
BAD = re.compile(r"/(blog|news|events?|category|tag|author|gallery|alumni|careers?|"
                 r"staff|faculty|about|contact|privacy|policy|scholarship|admission)", re.I)


def fetch(url: str, timeout: int = 25) -> str | None:
    for attempt in range(2):
        try:
            r = SESSION.get(url, timeout=timeout)
            if r.status_code == 200 and r.content:
                time.sleep(0.4)
                return r.text
            if r.status_code in (404, 410):
                return None
        except Exception:  # noqa: BLE001
            pass
    return None


def sitemap_urls(base: str) -> list[str]:
    urls = []
    for sm in ("sitemap_index.xml", "sitemap.xml", "wp-sitemap.xml"):
        xml = fetch(f"{base.rstrip('/')}/{sm}")
        if not xml:
            continue
        locs = [re.sub(r"^<!\[CDATA\[|\]\]>$", "", x).strip()
                for x in re.findall(r"<loc>\s*(.*?)\s*</loc>", xml, re.S)]
        if "<sitemapindex" in xml:
            for sub in locs[:8]:
                sub_xml = fetch(sub)
                if sub_xml:
                    urls.extend(re.sub(r"^<!\[CDATA\[|\]\]>$", "", x).strip()
                                for x in re.findall(r"<loc>\s*(.*?)\s*</loc>", sub_xml, re.S))
        else:
            urls.extend(locs)
        if urls:
            break
    return urls


def discover(base: str) -> list[str]:
    host = urlparse(base).netloc.replace("www.", "")
    cands = set()
    for u in sitemap_urls(base):
        u = urljoin(base, u)
        if urlparse(u).netloc.replace("www.", "") != host:
            continue
        if PROG_HINT.search(u) and not BAD.search(u):
            cands.add(u.split("#")[0])
    html = fetch(base)
    if html:
        soup = BeautifulSoup(html, "lxml")
        for a in soup.find_all("a", href=True):
            u = urljoin(base, a["href"]).split("#")[0]
            if urlparse(u).netloc.replace("www.", "") == host and PROG_HINT.search(u) and not BAD.search(u):
                cands.add(u)
    return sorted(cands)[:150]


def valid_duration(d):
    if not isinstance(d, str):
        return False
    return 1 <= len(d) <= 80 and bool(re.search(r"year|yr|month|sem|week", d, re.I))


def valid_intakes(i):
    return isinstance(i, str) and 2 <= len(i) <= 80


MONTHS = re.compile(r"january|february|march|april|may|june|july|august|september|october|november|december", re.I)


def normalise(rec: dict) -> dict:
    intakes = []
    for m in MONTHS.finditer(rec.get("intakes") or ""):
        name = m.group(0).capitalize()
        if name not in intakes:
            intakes.append(name)
    return {
        "url": rec.get("url"),
        "title": rec.get("title"),
        "mqa": rec.get("mqa_codes")[0] if rec.get("mqa_codes") else None,
        "mode": rec.get("mode") if isinstance(rec.get("mode"), str) and len(rec["mode"]) < 50 else None,
        "duration": rec.get("duration") if valid_duration(rec.get("duration")) else None,
        "intakes": intakes,
        "intakes_raw": rec.get("intakes") if valid_intakes(rec.get("intakes")) else None,
        "level": rec.get("level"),
        "field": None,
        "faculty": rec.get("faculty"),
        "awarding_country": None,
        "fees": {
            "local_myr": (rec.get("fees") or {}).get("local_myr"),
            "international_myr": (rec.get("fees") or {}).get("international_myr"),
            "raw": (rec.get("fees") or {}).get("raw"),
            "basis": (rec.get("fees") or {}).get("basis") or "total",
        },
        "requirements": rec.get("requirements_text") if rec.get("requirements_text") and len(rec["requirements_text"]) > 40 else None,
        "curriculum": None,
        "source": "official_course_page",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()

    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    out_dir = os.path.join(HERE, "_batches", f"batch-{args.batch}", "studymalaysia")
    os.makedirs(out_dir, exist_ok=True)

    for slug in args.slugs:
        doc = db.universities.find_one({"_id": slug})
        base = ((doc or {}).get("info") or {}).get("website") or ""
        if not base.startswith("http"):
            print(f"{slug}: no website")
            continue
        urls = discover(base)
        records = []
        for i, url in enumerate(urls, 1):
            rec = extract_programme(url)
            if rec and rec.get("title"):
                records.append(normalise(rec))
            if i % 20 == 0:
                print(f"  {slug} {i}/{len(urls)}")
        # Deduplicate by normalised title.
        seen, uniq = set(), []
        for r in records:
            key = re.sub(r"[^a-z0-9]+", " ", (r["title"] or "").lower()).strip()
            if key in seen:
                continue
            seen.add(key)
            uniq.append(r)
        json.dump(uniq, open(os.path.join(out_dir, f"{slug}.json"), "w"),
                  ensure_ascii=False, indent=1)
        print(f"{slug}: {len(uniq)} official programme records from {len(urls)} candidates")


if __name__ == "__main__":
    main()
