#!/usr/bin/env python3
"""Aggregate every MQA register page for each public university.

The register exposes multiple institution IDs per university (main campus,
branch campuses, older records).  Matching against only the main ID misses
programmes registered under a branch.  This script merges all IDs, then applies
the same strict name match as mqa_public.py.
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mqa_public import fetch_rows  # noqa: E402
from match import score_strict  # noqa: E402

IDS = {
    "um": [251], "iium": [252, 353], "ukm": [253, 356, 587], "usm": [264, 354, 625],
    "upm": [262, 1059], "uum": [1053, 266], "ums": [250], "unimas": [257, 573],
    "umt": [255], "upnm": [258], "unisza": [684, 247, 545], "utem": [260],
    "uthm": [847, 265], "utm": [1075, 261], "usim": [259], "upsi": [263],
    "umk": [592, 946], "umpsa": [254], "unimap": [256],
}
# UiTM: pull every branch ID from the public list.
KEYS = [("uitm", "teknologi mara")]


def uitm_ids() -> list[int]:
    import requests
    from bs4 import BeautifulSoup
    h = requests.get("https://www2.mqa.gov.my/mqr/english/eakrbyipta.cfm",
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=90).text
    s = BeautifulSoup(h, "lxml")
    ids = []
    for a in s.find_all("a", href=True):
        m = re.search(r"eiptaKPList(?:AA)?\.cfm\?IDAkrIPTS=(\d+)", a["href"])
        if m and "teknologi mara" in a.get_text(" ", strip=True).lower():
            ids.append(int(m.group(1)))
    return sorted(set(ids))


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    ids = dict(IDS)
    ids["uitm"] = uitm_ids()
    outdir = os.path.join(HERE, "_batches", "batch-pub", "mqa_all")
    os.makedirs(outdir, exist_ok=True)
    total = 0
    for slug, idlist in ids.items():
        rows, seen = [], set()
        for i in idlist:
            try:
                part = fetch_rows(i)
            except Exception as exc:  # noqa: BLE001
                print(slug, i, "failed", exc)
                continue
            for r in part:
                key = (r["program"].lower(), r["mqa"])
                if key not in seen:
                    seen.add(key)
                    rows.append(r)
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"),
                  ensure_ascii=False, indent=1)
        named = [r for r in rows if r["program"]]
        applied = 0
        for o in db.offerings.find({"_id": re.compile("^" + slug + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            acc = d.get("accreditation") if isinstance(d.get("accreditation"), dict) else {}
            if acc.get("mqa_code"):
                continue
            n = d.get("program_name") or ""
            n_en = d.get("program_name_en") or ""
            if not n and not n_en:
                continue
            best, bs = None, 0.0
            for r in named:
                sc = max(score_strict(n, r["program"]), score_strict(n_en, r["program"]))
                if sc > bs:
                    best, bs = r, sc
            if not best or bs < 0.8:
                continue
            acc.update({"mqa_code": best["mqa"], "mqa_programme": best["program"],
                        "mqa_source": "https://www2.mqa.gov.my/mqr/english/eiptaKPListAA.cfm",
                        "mqa_verified": True})
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.accreditation": acc,
                                              "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"{slug:8} ids {len(idlist):2} rows {len(rows):4} applied {applied}")
        total += applied
    print("total applied", total)


if __name__ == "__main__":
    main()
