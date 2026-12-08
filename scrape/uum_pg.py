#!/usr/bin/env python3
"""Scrape UUM postgraduate programme pages (requirements/duration).

The UUM admissions site publishes one page per master/doctorate programme with
the specific admission requirement text.  UUM's StudyMalaysia listing covers
only undergraduate programmes, so these pages are the source for the 70+
postgraduate offerings that previously had no detail.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402

FEE_URL = "https://uum.edu.my/index.php/admissions/fees/postgraduate"

BASE = "https://uum.edu.my"
CAT = BASE + "/index.php/admissions/application-guidelines/postgraduate"
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url: str, tries: int = 3) -> str:
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code == 200:
                return r.text
        except Exception:
            time.sleep(2)
    return ""


def catalogue() -> list[tuple[str, str]]:
    html = fetch(CAT)
    s = BeautifulSoup(html, "lxml")
    out = []
    for a in s.find_all("a", href=True):
        href = a["href"]
        if "/master-programmes/" in href or "/doctorate-programmes/" in href:
            name = a.get_text(" ", strip=True)
            if name and len(name) > 5:
                out.append((name, href if href.startswith("http") else BASE + href))
    # de-duplicate, keep order
    seen, uniq = set(), []
    for n, u in out:
        if u not in seen:
            seen.add(u)
            uniq.append((n, u))
    return uniq


def general_requirements() -> dict[str, str]:
    html = fetch(CAT)
    s = BeautifulSoup(html, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    txt = re.sub(r"\s+", " ", s.get_text(" ").replace("\xa0", " ")).strip()
    low = txt.lower()

    def block(start: str, end: str) -> str:
        i = txt.find(start)
        if i < 0:
            return ""
        j = txt.find(end, i + len(start))
        return txt[i:(j if j > 0 else i + 1800)].strip()

    cw = block("MASTER PROGRAMME (BY COURSEWORK", "MASTER PROGRAMME (BY RESEARCH)")
    rs = block("MASTER PROGRAMME (BY RESEARCH)", "ENGLISH LANGUAGE REQUIREMENTS")
    out = {}
    for key, text in (("coursework", cw), ("research", rs)):
        if text:
            out[key] = re.sub(r"^MASTER PROGRAMME \([^)]*\)\s*", "", text).strip()
    return out


def parse_page(url: str) -> dict:
    html = fetch(url)
    s = BeautifulSoup(html, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    txt = re.sub(r"\s+", " ", s.get_text(" ").replace("\xa0", " ")).strip()
    h1 = s.find("h1")
    title = re.sub(r"\s+", " ", h1.get_text(" ")).strip() if h1 else ""
    low = txt.lower()
    req = ""
    start = low.find("admission requirement")
    if start >= 0:
        ends = [low.find(k, start + 20) for k in
                ("programme structure", "tuition fee", "career", "mode a", "mode b")]
        ends = [e for e in ends if e > 0]
        end = min(ends) if ends else min(len(txt), start + 4000)
        req = txt[start:end].strip()
        req = re.sub(r"^.*?admission requirement\s*", "", req, flags=re.I)
        req = re.sub(r"\s+", " ", req).strip()
    dur = ""
    m = re.search(r"(?:programme\s+)?duration\s*[:\-]?\s*([^.]{3,120})", txt, re.I)
    if m:
        dur = m.group(1).strip()
    cm = re.search(r"(\d{2,3})\s*[- ]?\s*credits?[- ]?hours?", txt, re.I)
    credits = int(cm.group(1)) if cm else None
    low = txt.lower()
    mode = "research" if ("by research" in low or "research mode" in low) else (
        "coursework" if "coursework" in low else "")
    return {"title": title, "requirements": req, "duration": dur,
            "credits": credits, "mode": mode, "url": url}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    items = catalogue()
    print("catalogue pages", len(items))
    outdir = os.path.join(HERE, "_batches", "batch-pub", "uum_pg")
    os.makedirs(outdir, exist_ok=True)
    recs = []
    for name, url in items:
        r = parse_page(url)
        r["name"] = name
        recs.append(r)
    general = general_requirements()
    json.dump({"programmes": recs, "general": general},
              open(os.path.join(outdir, "uum_pg.json"), "w"),
              ensure_ascii=False, indent=1)
    withreq = [r for r in recs if len(r["requirements"]) > 40]
    print("parsed", len(recs), "with requirements", len(withreq),
          "general blocks", {k: len(v) for k, v in general.items()})
    if not args.apply:
        return
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    applied = 0
    for o in db.offerings.find({"_id": {"$regex": "^uum/(master|masters|phd|doctorate|postgraduate)/"}}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        if rq.get("academic_requirement"):
            continue
        n = d.get("program_name") or ""
        if not n:
            continue
        best, bs = None, 0.0
        for r in withreq:
            sc = score_strict(n, r["name"] or r["title"])
            if sc > bs:
                best, bs = r, sc
        lvl = o["_id"].split("/")[1]
        text = url = source = ""
        if best and bs >= 0.9:
            text, url, source = best["requirements"], best["url"], "uum_official"
        elif lvl in ("master", "masters") and general:
            key = "research" if "research" in n.lower() else "coursework"
            if general.get(key):
                text, url, source = general[key], CAT, "uum_official_general"
        if not text:
            continue
        rq = dict(rq)
        rq.update({"academic_requirement": text, "source_url": url, "source": source})
        sets = {"detail.requirements": rq, "detail.last_updated": "2026-11-30"}
        if best and bs >= 0.9 and best.get("duration"):
            sets["detail.duration"] = sets.get("detail.duration") or best["duration"]
        db.offerings.update_one({"_id": o["_id"]}, {"$set": sets})
        applied += 1
    print("applied", applied)

    # ---- fees: official UUM per-credit rates x official credit hours ----
    feepages = [r for r in recs if r.get("credits") and r.get("mode") == "coursework"]
    fees_applied = 0
    for o in db.offerings.find({"_id": {"$regex": "^uum/(master|masters)/"}}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        old = d.get("fees") if isinstance(d.get("fees"), dict) else {}
        if old.get("total") is not None:
            continue
        n = d.get("program_name") or ""
        if not n:
            continue
        best, bs = None, 0.0
        for r in feepages:
            sc = score_strict(n, r["name"] or r["title"])
            if sc > bs:
                best, bs = r, sc
        if not best or bs < 0.9:
            continue
        credits = best["credits"]
        if not (20 <= credits <= 80):
            continue
        if re.search(r"business administration", n, re.I):
            rl, ri = 600, 750          # MBA
        elif re.search(r"business management", n, re.I):
            rl, ri = 400, 600          # MBM
        else:
            rl, ri = 350, 550          # master's coursework except MBA
        local_total = credits * rl
        intl_total = credits * ri
        fees = {
            "currency": "USD", "total": round(usd_from_myr(local_total), 2),
            "per_year": None, "audience": "local", "verified": False, "estimated": True,
            "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
            "international_total": round(usd_from_myr(intl_total), 2),
            "original": {"currency": "MYR", "amount": local_total, "basis": "total",
                         "audience": "local", "source_url": FEE_URL,
                         "source": "uum_official_rates"},
            "notes": (f"UUM official postgraduate rates: RM{rl}/credit x {credits} credits "
                      f"= RM{local_total:,} (local); international RM{ri}/credit = "
                      f"RM{intl_total:,}. Tuition only; excludes registration/insurance. "
                      f"Credit hours from {best['url']}. Rate page: {FEE_URL}."),
        }
        db.offerings.update_one({"_id": o["_id"]},
                                {"$set": {"detail.fees": fees,
                                          "detail.last_updated": "2026-11-30"}})
        fees_applied += 1
    print("fees applied", fees_applied)


if __name__ == "__main__":
    main()
