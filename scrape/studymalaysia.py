#!/usr/bin/env python3
"""Scrape programme details from StudyMalaysia's standardised course pages.

StudyMalaysia publishes one page per programme with a consistent block:

    Mode … Duration … Intakes … Study Type … Level of Study … Field of Study …
    Faculty … Awarding Country … Exam Body … Fees <local>/Course / <intl>/Course
    (international) … Entry Requirements … Curriculum …

That makes it the reliable backbone for programme-level enrichment across all
private institutions. Every record keeps the source URL and the exact fee
strings so it can be re-verified.

    python3 scrape/studymalaysia.py --batch 02 qiu unitar um-wales swinburne
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://studymalaysia.com"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA})


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch(url: str, tries: int = 3, timeout: int = 30) -> str | None:
    for attempt in range(1, tries + 1):
        try:
            r = SESSION.get(url, timeout=timeout)
            if r.status_code == 200 and r.content:
                time.sleep(1.0)
                return r.text
            if r.status_code in (404, 410):
                return None
        except Exception:  # noqa: BLE001
            pass
        time.sleep(min(3 * attempt, 12))
    return None


def clean(s: str | None) -> str | None:
    if not s:
        return None
    s = re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip(" :|-")
    return s or None


def between(text: str, start: str, end: str, size: int = 600) -> str | None:
    m = re.search(start, text, re.I)
    if not m:
        return None
    rest = text[m.end():m.end() + size]
    e = re.search(end, rest, re.I)
    if e:
        rest = rest[:e.start()]
    return clean(rest)


MONTHS = re.compile(
    r"january|february|march|april|may|june|july|august|september|october|november|december", re.I)


def parse_intakes(raw: str | None) -> list[str]:
    if not raw:
        return []
    out = []
    for m in MONTHS.finditer(raw):
        name = m.group(0).strip().capitalize()
        if name not in out:
            out.append(name)
    return out


def parse_course(url: str, html: str) -> dict | None:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    h1 = soup.find("h1")
    title = clean(h1.get_text(" ")) if h1 else None
    if not title:
        t = soup.title.get_text(" ", strip=True) if soup.title else ""
        title = clean(t.split(" - ")[0])
    text = re.sub(r"\s+", " ", soup.get_text(" ").replace("\xa0", " "))

    # The information block is the most reliable part.
    mode = between(text, r"\bMode\b", r"\bDuration\b", 80)
    duration = between(text, r"\bDuration\b", r"\bIntakes\b|\bStudy Type\b|Level of Study", 100)
    intakes_raw = between(text, r"\bIntakes\b", r"\bStudy Type\b", 160)
    study_type = between(text, r"\bStudy Type\b", r"\bAvailable in Malaysia\b", 80)
    level = between(text, r"Level of Study", r"Field of Study", 100)
    field = between(text, r"Field of Study", r"Faculty", 160)
    faculty = between(text, r"\bFaculty\b", r"Awarding Country", 160)
    awarding = between(text, r"Awarding Country", r"Exam Body", 60)
    exam = between(text, r"Exam Body", r"\bFees\b", 120)

    fees = {"local_myr": None, "international_myr": None, "raw": None}
    fm = re.search(r"\bFees\s+([0-9][0-9,\.]*)\s*/\s*Course(?:\s*/\s*([0-9][0-9,\.]*)\s*/\s*Course)?", text, re.I)
    if fm:
        fees["raw"] = clean(fm.group(0))
        try:
            fees["local_myr"] = float(fm.group(1).replace(",", ""))
        except ValueError:
            pass
        if fm.group(2):
            try:
                fees["international_myr"] = float(fm.group(2).replace(",", ""))
            except ValueError:
                pass
    if not fees["local_myr"]:
        m = re.search(r"Local student fees\s*(?:RM|MYR)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)", text, re.I)
        if m:
            fees["local_myr"] = float(m.group(1).replace(",", ""))
            fees["raw"] = (fees["raw"] or "") + " | local " + m.group(0)
    if not fees["international_myr"]:
        m = re.search(r"International student fees\s*(?:RM|MYR)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)", text, re.I)
        if m:
            fees["international_myr"] = float(m.group(1).replace(",", ""))
            fees["raw"] = (fees["raw"] or "") + " | international " + m.group(0)
    # Some pages only give one number then "(international)".
    if fees["local_myr"] and not fees["international_myr"]:
        tail = text[fm.end():fm.end() + 40] if fm else ""
        if re.search(r"\(international\)", tail, re.I):
            fees["international_myr"] = fees["local_myr"]

    req = between(text, r"Entry Requirements", r"\bCurriculum\b", 4000)
    curriculum = between(text, r"\bCurriculum\b", r"All fees are in RM|Is .* the Right Choice|Explore Similar", 6000)

    mqa = None
    m = re.search(
        r"\b((?:MQA/(?:FA|PA|SWA|SA|WA)?\s?\d{1,5})"
        r"|(?:[NR]\d?/\d+(?:/\d+)+)"
        r"|(?:KPT/[A-Z0-9()/]+)"
        r"|(?:JPT/[A-Z0-9()/]+))", text[:2500])
    if m:
        mqa = clean(m.group(1))

    return {
        "url": url,
        "title": title,
        "mqa": mqa,
        "mode": mode,
        "duration": duration,
        "intakes": parse_intakes(intakes_raw),
        "intakes_raw": intakes_raw,
        "study_type": study_type,
        "level": level,
        "field": field,
        "faculty": faculty,
        "awarding_country": awarding,
        "exam_body": exam,
        "fees": fees,
        "requirements": req,
        "curriculum": curriculum,
        "fetched_at": now_iso(),
    }


def course_links(index_url: str) -> list[str]:
    html = fetch(index_url)
    if not html:
        return []
    soup = BeautifulSoup(html, "lxml")
    out = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/what/course/" in href:
            if href.startswith("/"):
                href = BASE + href
            out.add(href.split("?")[0].rstrip("/") + "/")
    return sorted(out)


def resolve_slug(our_slug: str, name: str, cached: dict) -> str | None:
    if our_slug in cached:
        return cached[our_slug]
    return our_slug


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()

    batch_dir = os.path.join(HERE, "_batches", f"batch-{args.batch}")
    out_dir = os.path.join(batch_dir, "studymalaysia")
    os.makedirs(out_dir, exist_ok=True)

    try:
        from pymongo import MongoClient
        db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    except ImportError:
        raise SystemExit("pymongo not installed")

    probe = {}
    probe_path = os.path.join(HERE, "_batches", "sm_slugs.json")
    if os.path.exists(probe_path):
        probe = json.load(open(probe_path))

    manifest = {}
    for slug in args.slugs:
        sm_slug = resolve_slug(slug, "", probe)
        index = f"{BASE}/edu/{sm_slug}/courses/"
        links = course_links(index)
        print(f"== {slug}: {len(links)} course links ({index})")
        records = []
        for i, url in enumerate(links, 1):
            html = fetch(url)
            if not html:
                continue
            rec = parse_course(url, html)
            if rec:
                rec["university_slug"] = slug
                rec["source"] = "studymalaysia"
                records.append(rec)
            if i % 10 == 0:
                print(f"   {i}/{len(links)}")
        json.dump(records, open(os.path.join(out_dir, f"{slug}.json"), "w"),
                  ensure_ascii=False, indent=1)
        manifest[slug] = {"index": index, "count": len(records)}
        print(f"   saved {len(records)}")

    json.dump(manifest, open(os.path.join(out_dir, "manifest.json"), "w"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
