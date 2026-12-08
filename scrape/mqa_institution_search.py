#!/usr/bin/env python3
"""Match MQA register rows from the institution search (which returns more rows
than the per-ID listing pages, e.g. professional/foundation qualifications)."""
from __future__ import annotations

import re
import sys
import os

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from match import score_strict  # noqa: E402

URL = "https://www2.mqa.gov.my/mqr/english/eakrResult.cfm"
UNIS = {
    "um": "University of Malaya",
    "ukm": "Universiti Kebangsaan Malaysia",
    "usm": "Universiti Sains Malaysia",
    "upm": "Universiti Putra Malaysia",
    "uum": "Universiti Utara Malaysia",
    "ums": "Universiti Malaysia Sabah",
    "unimas": "Universiti Malaysia Sarawak",
    "umt": "Universiti Malaysia Terengganu",
    "upnm": "Universiti Pertahanan Nasional Malaysia",
    "unisza": "Universiti Sultan Zainal Abidin",
    "utem": "Universiti Teknikal Malaysia Melaka",
    "uthm": "Universiti Tun Hussein Onn Malaysia",
    "utm": "Universiti Teknologi Malaysia",
    "usim": "Universiti Sains Islam Malaysia",
    "upsi": "Sultan Idris Education University",
    "umk": "Universiti Malaysia Kelantan",
    "umpsa": "Universiti Malaysia Pahang",
    "unimap": "Universiti Malaysia Perlis",
    "iium": "International Islamic University Malaysia",
}


def search(inst: str) -> list[tuple[str, str]]:
    data = {"NamaKPOper": "sebahagiannamakp", "NamakpStr": "",
            "NamaIPTSOper": "sebahagiannamaipts", "NamaIPTSStr": inst,
            "KodKPOper": "sebahagiankodkp", "KodKPStr": "", "BidangOper": "0",
            "penyampaianOper": "", "kendaliOper": "", "PeringkatOper": "",
            "TahapOper": "", "NegeriOper": "", "submit": "Search"}
    r = requests.post(URL, data=data, timeout=120,
                      headers={"User-Agent": "Mozilla/5.0",
                               "Referer": "https://www2.mqa.gov.my/mqr/english/ecarianakr.cfm"})
    s = BeautifulSoup(r.text, "lxml")
    out = []
    for tr in s.find_all("tr"):
        c = [x.get_text(" ", strip=True) for x in tr.find_all("td")]
        if len(c) >= 5 and re.search(r"MQA/|^[A-Z]\d{4,}", c[3]):
            out.append((c[4], c[3]))
    return out


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    total = 0
    for slug, inst in UNIS.items():
        try:
            rows = search(inst)
        except Exception as exc:  # noqa: BLE001
            print(slug, "search fail", exc)
            continue
        n = 0
        for o in db.offerings.find({"_id": re.compile("^" + slug + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            acc = d.get("accreditation") if isinstance(d.get("accreditation"), dict) else {}
            if acc.get("mqa_code"):
                continue
            nm = d.get("program_name") or ""
            ne = d.get("program_name_en") or ""
            if not nm and not ne:
                continue
            best, bs = None, 0.0
            for prog, code in rows:
                sc = max(score_strict(nm, prog), score_strict(ne, prog))
                if sc > bs:
                    best, bs = (prog, code), sc
            if not best or bs < 0.85:
                continue
            acc.update({"mqa_code": best[1], "mqa_programme": best[0],
                        "mqa_source": URL, "mqa_verified": True})
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.accreditation": acc,
                                              "detail.last_updated": "2026-11-30"}})
            n += 1
        if n:
            print(slug, "rows", len(rows), "applied", n)
        total += n
    print("total", total)


if __name__ == "__main__":
    main()
