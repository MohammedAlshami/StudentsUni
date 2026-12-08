#!/usr/bin/env python3
"""Fee extraction + USD normalisation helpers.

Every fee is kept with its original currency, the exact published amount and the
source URL. Conversion to USD is explicit and recorded, never implied.
"""
from __future__ import annotations

import re

import requests
from bs4 import BeautifulSoup

# Market rate checked 2026-11-30 (open.er-api.com / frankfurter.app).
USD_MYR_RATE = 4.1222
RATE_DATE = "2026-11-30"

UA = "curl/8.5.0"


def usd_from_myr(amount: float | None) -> float | None:
    if amount is None:
        return None
    return round(amount / USD_MYR_RATE, 2)


def myr_from_usd(amount: float | None) -> float | None:
    if amount is None:
        return None
    return round(amount * USD_MYR_RATE, 2)


def num(s: str | None) -> float | None:
    if not s:
        return None
    m = re.search(r"[0-9][0-9,]*(?:\.[0-9]+)?", s.replace("\xa0", " "))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", ""))
    except ValueError:
        return None


def parse_unienrol(html: str, source_url: str) -> list[dict]:
    """Rows: Course Name | [Campus] | Duration | Total Local Fees (RM) | Total International Fees (USD)."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        head = [c.get_text(" ", strip=True) for c in rows[0].find_all(["th", "td"])]
        if not any("Fee" in h for h in head):
            continue
        idx = {h: i for i, h in enumerate(head)}
        name_i = next((i for h, i in idx.items() if re.search(r"course|programme", h, re.I)), 0)
        dur_i = next((i for h, i in idx.items() if re.search(r"duration", h, re.I)), None)
        local_i = next((i for h, i in idx.items() if re.search(r"local", h, re.I)), None)
        intl_i = next((i for h, i in idx.items() if re.search(r"international", h, re.I)), None)
        for tr in rows[1:]:
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            if len(cells) <= max(x for x in [name_i, dur_i or 0, local_i or 0, intl_i or 0] if x is not None):
                continue
            name = cells[name_i]
            if not name or name.lower() == "course name":
                continue
            out.append({
                "program": name,
                "duration": cells[dur_i] if dur_i is not None and dur_i < len(cells) else None,
                "local_myr": num(cells[local_i]) if local_i is not None and local_i < len(cells) else None,
                "international_usd": num(cells[intl_i]) if intl_i is not None and intl_i < len(cells) else None,
                "source_url": source_url,
            })
    return out


def parse_fee_table(html: str, source_url: str) -> list[dict]:
    """Generic table with a programme column and local/international MYR columns."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if len(rows) < 2:
            continue
        head = [c.get_text(" ", strip=True) for c in rows[0].find_all(["th", "td"])]
        if not any(re.search(r"programme|program|course", h, re.I) for h in head):
            continue
        name_i = next(i for i, h in enumerate(head) if re.search(r"programme|program|course", h, re.I))
        local_i = next((i for i, h in enumerate(head) if re.search(r"local|malaysian", h, re.I)), None)
        intl_i = next((i for i, h in enumerate(head) if re.search(r"international", h, re.I)), None)
        if local_i is None and intl_i is None:
            continue
        for tr in rows[1:]:
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            if name_i >= len(cells):
                continue
            name = cells[name_i]
            if not name:
                continue
            out.append({
                "program": name,
                "duration": None,
                "local_myr": num(cells[local_i]) if local_i is not None and local_i < len(cells) else None,
                "international_myr": num(cells[intl_i]) if intl_i is not None and intl_i < len(cells) else None,
                "source_url": source_url,
            })
    return out


def parse_swinburne_course(html: str, source_url: str) -> dict | None:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" ").replace("\xa0", " "))
    h1 = soup.find("h1")
    title = re.sub(r"\s+", " ", h1.get_text(" ")).strip() if h1 else None
    local = intl = None
    basis = None
    m = re.search(r"Malaysian students?\s*(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*\((annual|total)\)", text, re.I)
    if m:
        local = num(m.group(1))
        basis = m.group(2).lower()
    else:
        m = re.search(r"Malaysian students?\s*(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)", text, re.I)
        if m:
            local = num(m.group(1))
    m = re.search(r"International students?\s*(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*\((annual|total)\)", text, re.I)
    if m:
        intl = num(m.group(1))
        basis = basis or m.group(2).lower()
    else:
        m = re.search(r"International students?\s*(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)", text, re.I)
        if m:
            intl = num(m.group(1))
    if not title or (local is None and intl is None):
        return None
    return {"program": title, "local_myr": local, "international_myr": intl,
            "basis": basis or "total", "source_url": source_url}


def get(url: str, timeout: int = 30) -> str | None:
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=timeout)
        if r.status_code == 200:
            return r.text
    except Exception:  # noqa: BLE001
        pass
    return None
