#!/usr/bin/env python3
"""Match MQA rows against both the current qualification name and its
"Previously known as" alias, which the earlier matcher discarded."""
from __future__ import annotations

import re
import sys
import os

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from match import score_strict  # noqa: E402
from mqa_public_all import IDS, uitm_ids  # noqa: E402

BASE = "https://www2.mqa.gov.my/mqr/english/"
LEVELS = (r"Bachelors Degree|Masters Degree|Doctoral Degree|Advanced Diploma|"
          r"Diploma|Foundation Programme|Certificate")
ROW = re.compile(r"^\s*(\d{1,4})\s+(.+?)\s+(MQA/[A-Z0-9]+)\s+(" + LEVELS + r")\s", re.I)
SPLIT = re.compile(r"(?:(?:\d{2}/\d{2}/\d{4}\s*-\s*\d{2}/\d{2}/\d{4})|"
                   r"(?:Starting\s+\d{2}/\d{2}/\d{4})|(?:Tiada|No validity))", re.I)


def rows_for(ipta: int) -> list[tuple[str, str, str]]:
    url = f"{BASE}eiptaKPListAA.cfm?IDAkrIPTS={ipta}"
    h = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=90).text
    s = BeautifulSoup(h, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    txt = re.sub(r"\s+", " ", s.get_text(" "))
    out = []
    for part in SPLIT.split(txt):
        m = ROW.match(part)
        if not m:
            continue
        raw = m.group(2).strip()
        bits = re.split(r"\s+Previously known as\s*:?\s*", raw, maxsplit=1, flags=re.I)
        cur = bits[0].strip()
        alias = bits[1].strip() if len(bits) > 1 else ""
        out.append((cur, alias, m.group(3)))
    return out


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    ids = dict(IDS)
    ids["uitm"] = uitm_ids()
    total = 0
    for slug, idlist in ids.items():
        rows = []
        for i in idlist:
            try:
                rows += rows_for(i)
            except Exception:
                pass
        if not rows:
            continue
        applied = 0
        for o in db.offerings.find({"_id": re.compile("^" + slug + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            acc = d.get("accreditation") if isinstance(d.get("accreditation"), dict) else {}
            if acc.get("mqa_code"):
                continue
            n = d.get("program_name") or ""
            ne = d.get("program_name_en") or ""
            if not n and not ne:
                continue
            best, bs = None, 0.0
            for cur, alias, code in rows:
                sc = max(score_strict(n, cur), score_strict(ne, cur),
                         score_strict(n, alias), score_strict(ne, alias))
                if sc > bs:
                    best, bs = (cur, alias, code), sc
            if not best or bs < 0.85:
                continue
            acc.update({"mqa_code": best[2], "mqa_programme": best[0],
                        "mqa_alias": best[1],
                        "mqa_source": f"{BASE}eiptaKPListAA.cfm", "mqa_verified": True})
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.accreditation": acc,
                                              "detail.last_updated": "2026-11-30"}})
            applied += 1
        if applied:
            print(slug, "applied", applied)
        total += applied
    print("total", total)


if __name__ == "__main__":
    main()
