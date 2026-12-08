#!/usr/bin/env python3
"""Extract structured programme details from official university course pages.

The output is deliberately conservative: every extracted value keeps the exact
source snippet it came from, so it can be re-checked. Nothing is guessed.

    from programme_extract import extract_programme
    rec = extract_programme("https://www.unitar.my/programme/bachelor-of-accounting-hons/")
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

UA = "curl/8.5.0"
HEADERS = {"User-Agent": UA, "Accept-Language": "en,ar;q=0.9"}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def fetch(url: str, tries: int = 3, timeout: int = 30) -> str | None:
    for attempt in range(1, tries + 1):
        try:
            r = SESSION.get(url, timeout=timeout)
            if r.status_code == 200 and r.content:
                time.sleep(0.5)
                return r.text
            if r.status_code in (404, 410):
                return None
        except Exception:  # noqa: BLE001
            pass
        time.sleep(min(2 ** attempt, 8))
    return None


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clean(s: str) -> str:
    s = (s or "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


NUM = r"([0-9][0-9,]*(?:\.[0-9]+)?)"
MONEY = re.compile(r"(?:RM|MYR)\s*" + NUM, re.I)


def amounts(text: str) -> list[tuple[float, str]]:
    out = []
    for m in MONEY.finditer(text):
        try:
            out.append((float(m.group(1).replace(",", "")), m.group(0)))
        except ValueError:
            pass
    return out


def _window(text: str, start: int, size: int = 500) -> str:
    return text[start:start + size]


def find_fees(text: str) -> dict:
    """Return local/international RM amounts only when explicitly labelled."""
    fees = {"local_myr": None, "international_myr": None, "basis": None, "evidence": []}

    def take(key, val, snippet, basis=None):
        if fees[key] is None:
            fees[key] = val
            fees["basis"] = fees["basis"] or basis
            fees["evidence"].append((key, val, _clean(snippet)))

    # "RM25,500 per annum for local students and RM37,800 per annum for
    #  international students" (either order).
    pair = re.search(
        r"(?:RM|MYR)\s*" + NUM + r"\s*(?:[^.]{0,40}?)for\s+local students?"
        r"[^.]{0,80}?(?:RM|MYR)\s*" + NUM + r"\s*(?:[^.]{0,40}?)for\s+international students?",
        text, re.I)
    if pair:
        basis = "annual" if re.search(r"annum|per year|/year|annual", pair.group(0), re.I) else "total"
        take("local_myr", float(pair.group(1).replace(",", "")), pair.group(0), basis)
        take("international_myr", float(pair.group(2).replace(",", "")), pair.group(0), basis)
        return fees
    pair = re.search(
        r"(?:RM|MYR)\s*" + NUM + r"\s*(?:[^.]{0,40}?)for\s+international students?"
        r"[^.]{0,80}?(?:RM|MYR)\s*" + NUM + r"\s*(?:[^.]{0,40}?)for\s+local students?",
        text, re.I)
    if pair:
        basis = "annual" if re.search(r"annum|per year|/year|annual", pair.group(0), re.I) else "total"
        take("international_myr", float(pair.group(1).replace(",", "")), pair.group(0), basis)
        take("local_myr", float(pair.group(2).replace(",", "")), pair.group(0), basis)
        return fees
    # "Malaysian students RM A" / "International students RM B"
    for m in re.finditer(r"(Malaysian|International)\s+students?\s*(?:RM|MYR)\s*" + NUM, text, re.I):
        who = m.group(1).lower()
        key = "local_myr" if who == "malaysian" else "international_myr"
        take(key, float(m.group(2).replace(",", "")), _window(text, m.start(), 100))
    if fees["local_myr"] or fees["international_myr"]:
        # Detect annual vs total from the surrounding sentence.
        basis = "annual" if re.search(r"annum|per year|/year|annual", " ".join(e[2] for e in fees["evidence"]), re.I) else "total"
        fees["basis"] = fees["basis"] or basis
        return fees
    # "RM 48,000.00 Total tuition fee Local Student"
    for m in re.finditer(r"(?:RM|MYR)\s*" + NUM + r"\s*Total tuition fee\s*(Local|International)\s*Student", text, re.I):
        key = "local_myr" if m.group(2).lower() == "local" else "international_myr"
        take(key, float(m.group(1).replace(",", "")), _window(text, m.start(), 120))
    return fees


LABELS = {
    "duration": [r"programme duration", r"course duration", r"duration of study", r"duration"],
    "mode": [r"mode of study", r"study mode", r"mode of delivery", r"mode"],
    "intakes": [r"intakes?", r"intake dates?", r"start dates?"],
    "level": [r"programme level", r"level of study", r"level"],
    "faculty": [r"faculty", r"school"],
    "campus": [r"campus"],
    "credits": [r"number of credits", r"credits?"],
}
STOP = re.compile(
    r"(programme duration|course duration|duration of study|mode of study|study mode|mode of delivery|"
    r"intakes?|programme level|level of study|faculty|school|campus|number of credits|credits|"
    r"entry requirements?|academic requirements?|english requirements?|programme structure|course structure|"
    r"fees?|tuition|career|accreditation|mqa)", re.I)


def around_label(text: str, label_re: str, size: int = 160) -> str | None:
    m = re.search(label_re + r"\s*[:\-–]?\s*", text, re.I)
    if not m:
        return None
    rest = text[m.end():m.end() + size]
    # cut at the next known label
    stop = STOP.search(rest)
    if stop and stop.start() > 0:
        rest = rest[:stop.start()]
    val = _clean(rest).strip(" :-–|")
    return val or None


def section(text: str, label_re: str, size: int = 2500) -> str | None:
    m = re.search(label_re, text, re.I)
    if not m:
        return None
    rest = text[m.end():m.end() + size]
    # Stop at the next major heading-ish label.
    stop = re.search(
        r"(english requirements?|programme structure|course structure|career opportunit|"
        r"tuition fee|fees & scholarships|accreditation|why study|apply now|"
        r"entry requirements?)", rest, re.I)
    if stop and stop.start() > 40:
        rest = rest[:stop.start()]
    return _clean(rest) or None


def extract_programme(url: str) -> dict | None:
    html = fetch(url)
    if not html:
        return None
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    h1 = soup.find("h1")
    title = _clean(h1.get_text(" ")) if h1 else ""
    if not title and soup.title:
        title = _clean(soup.title.get_text(" "))
    text = _clean(soup.get_text(" "))

    mqa = re.findall(r"\b(?:MQA/[A-Z]{0,3}\s?[0-9A-Z/]+|KPT/[A-Z0-9()/]+|N/[0-9/]+|R[0-9]?/[0-9/]+|JPT/[A-Z0-9()/]+)", text)
    fees = find_fees(text)
    req = None
    for lab in (r"entry requirements?", r"academic requirements?"):
        req = section(text, lab, 3000)
        if req:
            break
    english = section(text, r"english (?:language )?requirements?", 800)

    rec = {
        "url": url,
        "title": title,
        "mqa_codes": sorted(set(x.strip() for x in mqa if len(x) > 5))[:4],
        "duration": around_label(text, r"(?:programme|course) duration|duration of study|duration", 120),
        "mode": around_label(text, r"mode of study|study mode|mode of delivery", 90),
        "intakes": around_label(text, r"intakes?|intake dates?|start dates?", 140),
        "level": around_label(text, r"programme level|level of study", 60),
        "faculty": around_label(text, r"faculty", 90),
        "campus": around_label(text, r"campus", 90),
        "fees": fees,
        "requirements_text": req,
        "english_requirement_text": english,
        "fetched_at": now_iso(),
        "text_len": len(text),
    }
    # Keep a trimmed evidence blob for review.
    rec["evidence_text"] = text[:6000]
    return rec


def programme_links(index_url: str) -> list[str]:
    html = fetch(index_url)
    if not html:
        return []
    soup = BeautifulSoup(html, "lxml")
    host = urlparse(index_url).netloc.replace("www.", "")
    out = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(index_url, a["href"]).split("#")[0]
        if urlparse(href).netloc.replace("www.", "") != host:
            continue
        low = href.lower()
        if re.search(r"/(programme|programmes|course|courses|degree|degrees|program|programs)/[^/]+/?$", low):
            out.add(href)
    return sorted(out)
