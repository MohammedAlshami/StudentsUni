#!/usr/bin/env python3
"""Estimate the remaining UiTM fees from MQA credit hours and the official
2026 per-credit/fixed-fee pattern found in the published fee PDFs:
  tuition = credits x RM100 + RM125 per semester
Flagged estimated; never overwrites an existing fee.
"""
from __future__ import annotations

import re
import sys
import os

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from match import score_strict  # noqa: E402
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402

BASE = "https://www2.mqa.gov.my/mqr/english/"
LEVELS = (r"Bachelors Degree|Masters Degree|Doctoral Degree|Advanced Diploma|"
          r"Diploma|Foundation Programme|Certificate")
ROW = re.compile(r"^\s*(\d{1,4})\s+(.+?)\s+(MQA/[A-Z0-9]+)\s+(" + LEVELS + r")\s+(\d+|NA)\s", re.I)
SPLIT = re.compile(r"(?:(?:\d{2}/\d{2}/\d{4}\s*-\s*\d{2}/\d{2}/\d{4})|"
                   r"(?:Starting\s+\d{2}/\d{2}/\d{4})|(?:Tiada|No validity))", re.I)


def uitm_ids() -> list[int]:
    h = requests.get(BASE + "eakrbyipta.cfm", headers={"User-Agent": "Mozilla/5.0"}, timeout=90).text
    s = BeautifulSoup(h, "lxml")
    ids = []
    for a in s.find_all("a", href=True):
        m = re.search(r"eiptaKPList(?:AA)?\.cfm\?IDAkrIPTS=(\d+)", a["href"])
        if m and "teknologi mara" in a.get_text(" ", strip=True).lower():
            ids.append(int(m.group(1)))
    return sorted(set(ids))


def rows_for(ipta: int) -> list[tuple[str, int | None]]:
    url = f"{BASE}eiptaKPListAA.cfm?IDAkrIPTS={ipta}"
    h = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=90).text
    s = BeautifulSoup(h, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    txt = re.sub(r"\s+", " ", s.get_text(" "))
    out = []
    for part in SPLIT.split(txt):
        m = ROW.match(part)
        if m:
            prog = re.split(r"\s+Previously known as", m.group(2), flags=re.I)[0].strip()
            credits = int(m.group(5)) if m.group(5).isdigit() else None
            out.append((prog, credits))
    return out


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    rows = []
    ids = uitm_ids()
    print("ids", len(ids))
    for i in ids:
        try:
            rows += rows_for(i)
        except Exception as exc:  # noqa: BLE001
            print("fail", i, exc)
    rows = list({(p.lower(), c) for p, c in rows})
    print("mqa rows", len(rows))
    n = 0
    for o in db.offerings.find({"_id": re.compile("^uitm/")}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        fees = d.get("fees") if isinstance(d.get("fees"), dict) else {}
        if fees.get("total") is not None:
            continue
        name = d.get("program_name") or ""
        if not name:
            continue
        best, bs = None, 0.0
        for prog, cred in rows:
            if not cred:
                continue
            sc = score_strict(name, prog)
            if sc > bs:
                best, bs = cred, sc
        # semesters from duration, default by level
        dur = d.get("duration") or ""
        sm = re.search(r"(\d+)\s*(?:-|–)?\s*\d*\s*(?:sem|semester)", dur, re.I)
        sems = int(sm.group(1)) if sm else None
        if not sems:
            lvl = o["_id"].split("/")[1]
            sems = 2 if lvl in ("pre-university", "foundation") else (6 if lvl == "diploma" else 8)
        credits = best if (best and bs >= 0.8) else sems * 15
        total = credits * 100 + 125 * sems
        fee = {"currency": "USD", "total": round(usd_from_myr(total), 2),
               "per_year": None, "audience": "local", "verified": False,
               "estimated": True, "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
               "original": {"currency": "MYR", "amount": total, "basis": "total",
                            "audience": "local", "source_url": BASE,
                            "source": "uitm_credit_estimate"},
               "notes": (f"Estimated from UiTM 2026 per-credit pattern: {credits} credits x "
                         f"RM100 + {sems} semesters x RM125 = RM{total:,}. Credits from "
                         f"{'MQA register' if best and bs >= 0.8 else 'estimated 15/semester'}; "
                         f"not an official programme total.")}
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.fees": fee,
                                          "detail.last_updated": "2026-11-30"}})
        n += 1
    print("estimated fees applied", n)


if __name__ == "__main__":
    main()
