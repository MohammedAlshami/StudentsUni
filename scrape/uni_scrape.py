#!/usr/bin/env python3
"""Batch university scraper: competitor profiles + official site fee/calendar pages.

Usage:
    python3 scrape/uni_scrape.py --batch 02 qiu unitar um-wales swinburne

For each university it:
  * finds the matching profile page on every reference site (sitemap + fuzzy name match)
  * fetches the official university site and its fee / intake / academic-calendar pages
  * extracts page text and every HTML table (with fee columns flagged)
  * writes one JSON file per page under scrape/_batches/<batch>/raw/<source>/

Output is raw evidence only: parsing into the DB happens in a separate, reviewable step.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse, unquote

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "map"))
from normalize import best_name_match  # noqa: E402

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
# Some hosts (Hostinger CDN) 429 a browser UA but serve curl; rotate on block.
UAS = [
    UA,
    "curl/8.5.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Wget/1.21.4",
]
HEADERS = {"User-Agent": UA, "Accept-Language": "en,ar;q=0.9"}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)

CACHE_DIR = os.path.join(HERE, "_sitemaps")

# Reference sites. `match` is a substring/regex applied to the decoded URL.
SITES = {
    "abeer": {
        "name": "Abeer Education",
        "sitemaps": ["https://abeereducation.com/sitemap.xml"],
        "url_has": "/universities/",
        "exclude": ["/universities/page", "/universities/category/"],
    },
    "pioneer4ss": {
        "name": "Pioneer",
        "sitemaps": [
            "https://pioneer4ss.com/ar/page-sitemap1.xml",
            "https://pioneer4ss.com/ar/page-sitemap2.xml",
        ],
        "url_has": "/universities/",
        "exclude": ["page-sitemap"],
    },
    "iei": {
        "name": "IEI Asia",
        "sitemaps": [
            "https://www.iei.asia/page-sitemap1.xml",
            "https://www.iei.asia/page-sitemap2.xml",
        ],
        "url_has": None,
        "exclude": [],
    },
    "youruni": {
        "name": "Your-Uni",
        "sitemaps": ["https://your-uni.com/page-sitemap.xml"],
        "url_has": None,
        "exclude": [],
    },
    "omni": {
        "name": "Omni Malaysia",
        "sitemaps": ["https://www.omnimalaysia.com/sitemap.xml"],
        "url_has": None,
        "exclude": [],
    },
    "maiga": {
        "name": "Maiga",
        "sitemaps": ["https://maigaedu.com/sitemap-universities.xml"],
        "url_has": None,
        "exclude": [],
    },
}

UNI_URL_HINT = re.compile(r"(university|universiti|univ|جامعة|جامعه|كلية|college)", re.I)
FEE_HEADER = re.compile(r"(fee|tuition|price|cost|amount|rm\b|myr|usd|رسوم|تكلفة|الرسوم)", re.I)
CAL_HINT = re.compile(r"(academic[- _]?calendar|calendar|kalendar|intake|intakes|semester|term dates)", re.I)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch(url: str, tries: int = 4, timeout: int = 30) -> str | None:
    for attempt in range(1, tries + 1):
        try:
            ua = UAS[(attempt - 1) % len(UAS)]
            r = SESSION.get(url, timeout=timeout, headers={"User-Agent": ua})
            if r.status_code == 200 and r.content:
                time.sleep(0.6)
                return r.text
            if r.status_code in (404, 410):
                return None
            if r.status_code in (403, 429):
                wait = int(r.headers.get("Retry-After") or 0) or min(2 * attempt, 12)
                time.sleep(wait)
                continue
        except Exception:  # noqa: BLE001
            pass
        time.sleep(min(2 ** attempt, 8))
    return None


def soup_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ")).strip()


def cell_text(cell) -> str:
    return re.sub(r"\s+", " ", cell.get_text(" ", strip=True)).strip()


def parse_tables(soup: BeautifulSoup) -> list[dict]:
    out = []
    for table in soup.find_all("table"):
        rows = []
        for tr in table.find_all("tr"):
            cells = [cell_text(c) for c in tr.find_all(["th", "td"])]
            if any(cells):
                rows.append(cells)
        if not rows:
            continue
        header = rows[0]
        # If the first row looks like data, synthesise headers.
        if not any(FEE_HEADER.search(c) for c in header) and any(
            FEE_HEADER.search(c) for row in rows[1:3] for c in row
        ):
            header = [f"col{i}" for i in range(len(rows[0]))]
        else:
            rows = rows[1:]
        fee_cols = [i for i, h in enumerate(header) if FEE_HEADER.search(h)]
        currency = None
        blob = " ".join(header) + " " + " ".join(c for row in rows[:3] for c in row)
        if re.search(r"\bRM\b|MYR|ringgit", blob, re.I):
            currency = "MYR"
        elif re.search(r"USD|\$|دولار", blob, re.I):
            currency = "USD"
        out.append({
            "header": header,
            "rows": rows,
            "fee_columns": fee_cols,
            "currency": currency,
        })
    return out


def extract(url: str) -> dict | None:
    html = fetch(url)
    if not html:
        return None
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    text = soup_text(soup)
    return {
        "url": url,
        "title": title,
        "text": text,
        "tables": parse_tables(soup),
        "fetched_at": now_iso(),
    }


# ---------------------------------------------------------------------------
# Reference-site discovery
# ---------------------------------------------------------------------------
def sitemap_urls(site: str) -> list[str]:
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache = os.path.join(CACHE_DIR, f"{site}.json")
    if os.path.exists(cache):
        age = time.time() - os.path.getmtime(cache)
        if age < 7 * 86400:
            return json.load(open(cache))
    conf = SITES[site]
    urls: list[str] = []
    for sm in conf["sitemaps"]:
        xml = fetch(sm)
        if not xml:
            continue
        if "<sitemapindex" in xml:
            subs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
            for sub in subs:
                sub_xml = fetch(sub)
                if sub_xml:
                    urls.extend(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sub_xml))
        else:
            urls.extend(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml))
    urls = sorted(set(urls))
    json.dump(urls, open(cache, "w"))
    return urls


def candidate_pages(site: str) -> list[str]:
    conf = SITES[site]
    out = []
    for url in sitemap_urls(site):
        if conf.get("url_has") and conf["url_has"] not in url:
            continue
        if any(x and x in url for x in conf.get("exclude", [])):
            continue
        if url.rstrip("/").endswith("/universities"):
            continue
        # Sites with a dedicated /universities/ section are already filtered;
        # elsewhere require a university hint in the URL.
        if conf.get("url_has") or UNI_URL_HINT.search(unquote(url)):
            out.append(url)
    return out


def match_reference_pages(uni: dict, site: str, limit: int = 2) -> list[dict]:
    """Return candidate pages whose URL or title best matches the university."""
    names = [n for n in (uni.get("aliases") or [uni.get("name", "")]) if n]
    names.append(uni.get("name_ar") or "")
    scored = []
    for url in candidate_pages(site):
        decoded = unquote(url).replace("-", " ").replace("/", " ")
        score, jac = best_name_match([decoded], [n for n in names if n])
        # URL slug only: require a decent hit before spending a request on the title.
        if score >= 0.62:
            scored.append((score, jac, url))
    scored.sort(reverse=True)
    picked = []
    for score, jac, url in scored[:limit]:
        page = extract(url)
        if not page:
            continue
        title_score, _ = best_name_match([page["title"], unquote(url)], [n for n in names if n])
        if max(score, title_score) < 0.62:
            continue
        page.update({"score": round(max(score, title_score), 3), "site": site,
                     "matched_by": "url+title"})
        picked.append(page)
    return picked


# ---------------------------------------------------------------------------
# Official site discovery
# ---------------------------------------------------------------------------
def _locs(xml: str, base: str) -> list[str]:
    """Extract <loc> values, handling CDATA and relative paths."""
    out = []
    for raw in re.findall(r"<loc>\s*(.*?)\s*</loc>", xml, re.S):
        raw = raw.strip()
        raw = re.sub(r"^<!\[CDATA\[|\]\]>$", "", raw).strip()
        if raw:
            out.append(urljoin(base, raw))
    return out


def official_pages(website: str) -> list[str]:
    if not website:
        return []
    base = website.rstrip("/")
    urls: list[str] = []
    # WordPress / common sitemaps
    for sm in ("sitemap_index.xml", "sitemap.xml", "wp-sitemap.xml"):
        xml = fetch(f"{base}/{sm}")
        if not xml:
            continue
        locs = _locs(xml, base)
        if "<sitemapindex" in xml:
            for sub in locs[:8]:
                if re.search(r"(post|tag|author|category|attachment|video|faq|testimonial)", sub, re.I):
                    continue
                sub_xml = fetch(sub)
                if sub_xml:
                    urls.extend(_locs(sub_xml, sub))
        else:
            urls.extend(locs)
        if urls:
            break
    # Homepage nav links always, to catch pages missing from the sitemap.
    html = fetch(base)
    if html:
        soup = BeautifulSoup(html, "lxml")
        for a in soup.find_all("a", href=True):
            href = urljoin(base + "/", a["href"])
            if urlparse(href).netloc.replace("www.", "") == urlparse(base).netloc.replace("www.", ""):
                urls.append(href)
    return sorted(set(u.split("#")[0] for u in urls))


BAD_PATH = re.compile(r"(blog|/news|/events?|/post|/category|/tag/|/author|/gallery|/alumni|/careers?|/donate)", re.I)


def pick_official_targets(uni: dict, limit: int = 8) -> list[str]:
    website = uni.get("website") or ""
    if not website.startswith("http"):
        return []
    base = website.rstrip("/")
    host = urlparse(base).netloc.replace("www.", "")
    urls = official_pages(website)
    scored = []
    for url in urls:
        p = urlparse(url)
        if p.netloc.replace("www.", "") != host:
            continue
        low = unquote(url).lower()
        score = 0
        if re.search(r"/(fees?|tuition-fees?|study-fees?|paying-fees|fee-structure|yuran|bayaran)(/|$|-|\.)", low):
            score += 12
        if re.search(r"(tuition|fee|yuran|bayaran)", low):
            score += 4
        if re.search(r"/(academic-calendar|student-calendar|calendar|kalendar|academic-year|term-dates)(/|$|-|\.)", low):
            score += 12
        if re.search(r"(calendar|kalendar)", low):
            score += 4
        if re.search(r"(intake|semester|term-date)", low):
            score += 6
        if re.search(r"(admission|entry-requirement|how-to-apply)", low):
            score += 4
        if re.search(r"(programmes?|programs?|courses?)(/|$)", low):
            score += 3
        if BAD_PATH.search(low):
            score -= 12
        if score:
            scored.append((score, url))
    scored.sort(key=lambda x: (-x[0], x[1]))
    targets: list[str] = [base + "/"]
    for _, url in scored:
        if url not in targets:
            targets.append(url)
    return targets[:limit]


# ---------------------------------------------------------------------------
# Main per-batch run
# ---------------------------------------------------------------------------
def load_universities(slugs: list[str]) -> dict[str, dict]:
    try:
        from pymongo import MongoClient
    except ImportError:
        sys.exit("pymongo is not installed")
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    checklist = {}
    path = os.path.join(os.path.dirname(HERE), "deepdive-checklist.json")
    if os.path.exists(path):
        for item in json.load(open(path)).get("universities", []):
            checklist[item.get("slug")] = item.get("name")
    out = {}
    for slug in slugs:
        doc = db.universities.find_one({"_id": slug})
        if not doc:
            print(f"  ! no university document for {slug}")
            continue
        info = doc.get("info", {})
        db_name = (info.get("name") or "").strip()
        known = checklist.get(slug) or ""
        name = known or (db_name if db_name and db_name != slug else slug)
        aliases = [x for x in [known, db_name if db_name != slug else "", info.get("abbreviation") or ""] if x]
        aliases += [slug.replace("-", " ")]
        out[slug] = {
            "slug": slug,
            "name": name,
            "name_ar": info.get("name_ar"),
            "abbreviation": info.get("abbreviation"),
            "website": info.get("website"),
            "type": info.get("type"),
            "aliases": aliases,
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True, help="batch folder name, e.g. 02")
    ap.add_argument("--sites", default=",".join(SITES), help="comma-separated reference sites, or none")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()

    batch_dir = os.path.join(HERE, "_batches", f"batch-{args.batch}")
    raw_dir = os.path.join(batch_dir, "raw")
    os.makedirs(raw_dir, exist_ok=True)

    unis = load_universities(args.slugs)
    sites = [] if args.sites == "none" else [s for s in args.sites.split(",") if s]
    manifest = {"batch": args.batch, "created_at": now_iso(), "universities": {}}

    for slug, uni in unis.items():
        print(f"== {slug} ({uni['name']})")
        entry = {"info": uni, "reference": {}, "official": []}

        for site in sites:
            pages = match_reference_pages(uni, site)
            if pages:
                entry["reference"][site] = [{"url": p["url"], "title": p["title"],
                                             "score": p["score"]} for p in pages]
                print(f"   {site}: {len(pages)} page(s)")
            for p in pages:
                out = os.path.join(raw_dir, site, f"{slug}.json")
                os.makedirs(os.path.dirname(out), exist_ok=True)
                # Keep only the best page per site+uni to avoid noise.
                if not os.path.exists(out):
                    json.dump(p, open(out, "w"), ensure_ascii=False, indent=1)

        targets = pick_official_targets(uni)
        for url in targets:
            page = extract(url)
            if not page:
                continue
            # Only keep pages that mention fees or calendars at all.
            blob = page["text"].lower()
            if not (FEE_HEADER.search(blob) or CAL_HINT.search(blob)):
                continue
            page.update({"site": "official", "score": 1.0})
            entry["official"].append({"url": url, "title": page["title"]})
            safe = re.sub(r"[^a-z0-9]+", "-", url.lower()).strip("-")[-120:]
            out = os.path.join(raw_dir, "official", slug, f"{safe}.json")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            json.dump(page, open(out, "w"), ensure_ascii=False, indent=1)
        print(f"   official: {len(entry['official'])} page(s)")

        manifest["universities"][slug] = entry

    json.dump(manifest, open(os.path.join(batch_dir, "manifest.json"), "w"),
              ensure_ascii=False, indent=1)
    print(f"\nwrote {batch_dir}")


if __name__ == "__main__":
    main()
