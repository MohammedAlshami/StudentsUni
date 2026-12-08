#!/usr/bin/env python3
"""UPNM localisation bridge.

UPNM's catalogue is stored in Malay, while the MQA register and StudyMalaysia
list the English programme names.  Map each offering slug to its official
English name, attach the MQA code from the register and apply the local
per-semester fee where StudyMalaysia publishes a numeric one.
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402

EN = {
    "sarjana-muda-doktor-perubatan": "Doctor of Medicine",
    "sarjana-muda-hubungan-antarabangsa": "Bachelor of International Relations (Diplomacy and International Security)",
    "sarjana-muda-kejuruteraan-awam": "Bachelor of Civil Engineering with Honours",
    "sarjana-muda-kejuruteraan-elektrik-dan-elektronik": "Bachelor of Electrical and Electronics Engineering with Honours",
    "sarjana-muda-kejuruteraan-mekanikal": "Bachelor of Mechanical Engineering",
    "sarjana-muda-penerbangan": "Bachelor of Aviation",
    "sarjana-muda-pengajian-strategi": "Bachelor of Strategy Studies",
    "sarjana-muda-pengurusan-pertahanan-dan-keselamatan": "Bachelor of Management (Defence and Security)",
    "sarjana-muda-pengurusan-rantaian-bekalan-dan-logistik": "Bachelor of Business Administration (Supply Chain and Logistics)",
    "sarjana-muda-pengurusan-sumber-manusia-pertahanan": "Bachelor of Defence Human Resource Management",
    "sarjana-muda-penyelidikan-operasi": "Bachelor of Operations Research with Data Science",
    "sarjana-muda-pertahanan-dan-keselamatan-islam": "Bachelor of Islamic Defence and Security",
    "sarjana-muda-sains-kecergasan-pertahanan": "Bachelor of Defence Fitness Science",
    "sarjana-muda-sains-kepolisan-keselamatan-global-dan-perisikan": "Bachelor of Policing, Global Security and Intelligence",
    "sarjana-muda-sains-komputer": "Bachelor of Computer Science",
    "sarjana-muda-sains-komputer-kepintaran-buatan": "Bachelor of Computer Science (Artificial Intelligence)",
    "sarjana-muda-sains-komputer-keselamatan-sistem-komputer": "Bachelor of Computer Science (Computer Systems Security)",
    "sarjana-muda-sains-logistik-dan-pengangkutan-maritim": "Bachelor of Science in Logistics and Maritime Transportation",
    "sarjana-muda-sains-sosial-bahasa-dan-komunikasi-silang-budaya": "Bachelor of Social Sciences (Languages and Cross Cultural Communication)",
    "sarjana-muda-teknologi-maritim": "Bachelor in Maritime Technology",
    "diploma-kecergasan-pertahanan": "Diploma in Defence Fitness",
    "diploma-pengurusan-logistik": "Diploma in Logistics Management",
    "diploma-pentadbiran-perniagaan": "Diploma in Business Administration",
    "diploma-tahfiz-dan-tafsir-al-quran": "Diploma of Tahfiz and Tafsir Al-Quran",
    "asasi-perubatan": "Foundation in Medical Science",
    "asasi-kejuruteraan-dan-teknologi": "Foundation in Engineering and Technology",
    "asasi-pengurusan-dan-strategi": "Foundation in Management and Strategy",
    "asasi-pengurusan-dan-strategi-elektif-pengajian-islam": "Foundation in Management and Strategy (Islamic Studies)",
}

FEES = {
    "sarjana-muda-pengurusan-sumber-manusia-pertahanan": (550, 6),
    "sarjana-muda-kejuruteraan-mekanikal": (700, 8),
    "sarjana-muda-pengurusan-pertahanan-dan-keselamatan": (550, 6),
    "sarjana-muda-teknologi-maritim": (620, 6),
    "sarjana-muda-kejuruteraan-awam": (700, 8),
    "sarjana-muda-sains-komputer-keselamatan-sistem-komputer": (620, 6),
    "sarjana-muda-pengajian-strategi": (550, 6),
    "sarjana-muda-sains-komputer-kepintaran-buatan": (620, 6),
    "sarjana-muda-sains-sosial-bahasa-dan-komunikasi-silang-budaya": (550, 6),
}


def main() -> None:
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    rows = json.load(open(os.path.join(HERE, "_batches", "batch-pub", "mqa", "upnm.json")))
    url = "https://www2.mqa.gov.my/mqr/english/eiptaKPListAA.cfm?IDAkrIPTS=258"
    fee_url = "https://studymalaysia.com/edu/upnm/courses/"
    m = f = 0
    for slug, english in EN.items():
        o = db.offerings.find_one({"_id": {"$regex": "^upnm/[^/]+/" + re.escape(slug) + "$"}})
        if not o:
            print("  no offering for", slug)
            continue
        d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
        d["program_name_en"] = english
        acc = d.get("accreditation") if isinstance(d.get("accreditation"), dict) else {}
        best, bs = None, 0.0
        for r in rows:
            sc = score_strict(english, r["program"])
            if sc > bs:
                best, bs = r, sc
        if best and bs >= 0.75 and not acc.get("mqa_code"):
            acc.update({"mqa_code": best["mqa"], "mqa_programme": best["program"],
                        "mqa_source": url, "mqa_verified": True})
            m += 1
        update = {"detail.program_name_en": english}
        if acc:
            update["detail.accreditation"] = acc
        if slug in FEES and (d.get("fees") or {}).get("total") is None:
            per, sems = FEES[slug]
            total = per * sems
            update["detail.fees"] = {
                "currency": "USD", "total": round(usd_from_myr(total), 2), "per_year": None,
                "audience": "local", "verified": False, "estimated": True,
                "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                "original": {"currency": "MYR", "amount": total, "basis": "total",
                             "audience": "local", "source_url": fee_url,
                             "source": "studymalaysia_listing"},
                "notes": f"StudyMalaysia UPNM listing: local RM {per:,}/sem x {sems} = RM {total:,} ({fee_url}).",
            }
            f += 1
        db.offerings.update_one({"_id": o["_id"]}, {"$set": update})
    print("upnm english names", len(EN), "mqa", m, "fees", f)


if __name__ == "__main__":
    main()
