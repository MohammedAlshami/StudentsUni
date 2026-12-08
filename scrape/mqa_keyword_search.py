#!/usr/bin/env python3
"""Search the MQA register by programme keyword and attach codes for UiTM rows
that match a missing offering at high confidence."""
from __future__ import annotations

import json
import re
import sys
import time

import requests
from bs4 import BeautifulSoup

HERE = "/home/shami/projects/StudentsUni/scrape"
sys.path.insert(0, HERE)
from match import score_strict  # noqa: E402

URL = "https://www2.mqa.gov.my/mqr/english/eakrResult.cfm"
TERMS = [
    "Islamic Education", "Early Childhood", "Guidance and Counseling",
    "Instructional Multimedia", "Visual Arts Education", "Drama and Theatre",
    "Arabic Language Education", "Malay Language Education",
    "Corporate Communication", "Media and Communication", "Speech Communication",
    "Visual Communication Design", "Sports Coaching", "Syariah", "Banking",
    "Information Systems", "Software Engineering", "Game Technology",
    "Multimedia", "Network Technology", "Web Technology", "Animal Science",
    "Aquaculture", "Aquatic Science", "Biochemistry", "Crop Protection",
    "Fisheries", "Food Biotechnology", "Genetic Resources", "Geology",
    "Geospatial", "Human Development", "Industrial Chemistry",
    "Instrumental Analytical Chemistry", "Marine Science", "Resource Economics",
    "Resource Management", "Surveying", "Wood Science",
]


def search(term: str) -> list[tuple[str, str, str]]:
    data = {"NamaKPOper": "sebahagiannamakp", "NamakpStr": term,
            "NamaIPTSOper": "sebahagiannamaipts", "NamaIPTSStr": "",
            "KodKPOper": "sebahagiankodkp", "KodKPStr": "", "BidangOper": "0",
            "penyampaianOper": "", "kendaliOper": "", "PeringkatOper": "",
            "TahapOper": "", "NegeriOper": "", "submit": "Search"}
    r = requests.post(URL, data=data, timeout=90,
                      headers={"User-Agent": "Mozilla/5.0",
                               "Referer": "https://www2.mqa.gov.my/mqr/english/ecarianakr.cfm"})
    s = BeautifulSoup(r.text, "lxml")
    out = []
    for tr in s.find_all("tr"):
        c = [x.get_text(" ", strip=True) for x in tr.find_all("td")]
        if len(c) >= 5 and "teknologi mara" in c[2].lower():
            m = re.search(r"MQA/[A-Z0-9]+", c[3])
            if m:
                out.append((c[2], c[4], m.group(0)))  # institution, programme, code
    return out


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    miss = []
    for o in db.offerings.find({"_id": re.compile("^uitm/")}):
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        acc = d.get("accreditation") if isinstance(d.get("accreditation"), dict) else {}
        if acc.get("mqa_code"):
            continue
        n = d.get("program_name") or ""
        if n:
            miss.append((n, o["_id"]))
    applied = 0
    for term in TERMS:
        try:
            rows = search(term)
        except Exception as exc:  # noqa: BLE001
            print("search fail", term, exc)
            continue
        for n, oid in miss:
            best, bs = None, 0.0
            for _inst, prog, code in rows:
                sc = score_strict(n, prog)
                if sc > bs:
                    best, bs = (prog, code), sc
            if best and bs >= 0.85:
                o = db.offerings.find_one({"_id": oid})
                d = o.get("detail") or {}
                acc = d.get("accreditation") if isinstance(d.get("accreditation"), dict) else {}
                if acc.get("mqa_code"):
                    continue
                acc.update({"mqa_code": best[1], "mqa_programme": best[0],
                            "mqa_source": URL, "mqa_verified": True})
                db.offerings.update_one({"_id": oid},
                                        {"$set": {"detail.accreditation": acc,
                                                  "detail.last_updated": "2026-11-30"}})
                print(f"{bs:.2f} {best[1]} {n[:45]} <- {best[0][:45]}")
                applied += 1
        time.sleep(0.3)
    print("applied", applied)


if __name__ == "__main__":
    main()
