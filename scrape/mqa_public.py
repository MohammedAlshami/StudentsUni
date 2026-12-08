#!/usr/bin/env python3
"""Populate MQA codes for public universities from the MQA qualifications register.

Register pages: https://www2.mqa.gov.my/mqr/english/eiptaKPListAA.cfm?IDAkrIPTS=<id>
Each page lists every accredited qualification with its MQA code, level and
validity period.  We parse those rows and attach the code to the matching
offering (strict programme-name match), never overwriting an existing code.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from match import score_strict  # noqa: E402

BASE = "https://www2.mqa.gov.my/mqr/english/"

# Main campus register id per university slug.
UNIS = {
    "iium": 252, "upsi": 263, "ukm": 253, "umk": 592, "umpsa": 254,
    "unimap": 256, "ums": 250, "unimas": 257, "umt": 255, "upnm": 258,
    "upm": 262, "usim": 259, "usm": 264, "unisza": 545, "utem": 260,
    "utm": 261, "uitm": 248, "uthm": 265, "uum": 266, "um": 251,
}

LEVELS = (r"Bachelors Degree|Masters Degree|Doctoral Degree|Advanced Diploma|"
          r"Diploma|Foundation Programme|Certificate")
ROW = re.compile(
    r"^\s*(\d{1,4})\s+(.+?)\s+(MQA/[A-Z0-9]+)\s+(" + LEVELS + r")\s", re.I)
SPLIT = re.compile(
    r"(?:(?:\d{2}/\d{2}/\d{4}\s*-\s*\d{2}/\d{2}/\d{4})|"
    r"(?:Starting\s+\d{2}/\d{2}/\d{4})|(?:Tiada|No validity))", re.I)


def fetch_rows(ipta_id: int) -> list[dict]:
    url = f"{BASE}eiptaKPListAA.cfm?IDAkrIPTS={ipta_id}"
    html = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=90).text
    s = BeautifulSoup(html, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    txt = re.sub(r"\s+", " ", s.get_text(" "))
    rows = []
    prev = None
    for part in SPLIT.split(txt):
        m = ROW.match(part)
        if m:
            prog = re.split(r"\s+Previously known as", m.group(2), flags=re.I)[0].strip()
            rows.append({"no": int(m.group(1)), "program": prog,
                         "mqa": m.group(3), "level": m.group(4)})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="*", default=sorted(UNIS))
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-pub", "mqa")
    os.makedirs(outdir, exist_ok=True)
    total = 0
    for slug in args.slugs:
        ipta = UNIS.get(slug)
        if not ipta:
            print(f"== {slug}: no register id"); continue
        try:
            rows = fetch_rows(ipta)
        except Exception as exc:  # noqa: BLE001
            print(f"== {slug}: fetch failed {exc}"); continue
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"),
                  ensure_ascii=False, indent=1)
        named = [r for r in rows if r["program"]]
        print(f"== {slug}: {len(rows)} register rows")
        if not args.apply:
            continue
        applied = 0
        for o in db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            n = d.get("program_name")
            n_en = d.get("program_name_en") or ""
            if not n and not n_en:
                continue
            acc = d.get("accreditation") if isinstance(d.get("accreditation"), dict) else {}
            if acc.get("mqa_code"):
                continue
            best, bs = None, 0.0
            for r in named:
                sc = max(score_strict(n, r["program"]), score_strict(n_en, r["program"]))
                if sc > bs:
                    best, bs = r, sc
            if not best or bs < 0.8:
                continue
            acc.update({"mqa_code": best["mqa"], "mqa_programme": best["program"],
                        "mqa_source": f"{BASE}eiptaKPListAA.cfm?IDAkrIPTS={ipta}",
                        "mqa_verified": True})
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.accreditation": acc,
                                              "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"   applied {applied}")
        total += applied
    print("total applied", total)


if __name__ == "__main__":
    main()
