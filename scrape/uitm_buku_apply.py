#!/usr/bin/env python3
"""Attach UiTM BUKU-SYARAT requirements by translating Malay programme names.

MyUPU provides clean Malay names keyed by UPU code; the BUKU SYARAT pages give
the UiTM code and requirement body keyed by the same UPU code.  This script
translates the Malay name with a term glossary, matches it to the English
catalogue and writes the official requirement body.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from match import score_strict  # noqa: E402

MYUPU = "/tmp/opencode/myupu_prog.html"
BUKU = os.path.join(HERE, "_batches", "batch-pub", "uitm_buku.json")

# Malay -> English, longest phrases first.
GLOSS = {
    "pengajaran bahasa inggeris sebagai bahasa kedua": "teaching english as a second language",
    "kejuruteraan elektrik dan elektronik": "electrical and electronics engineering",
    "perancangan bandar dan wilayah": "town and regional planning",
    "komunikasi profesional": "professional communication",
    "pendidikan awal kanak-kanak": "early childhood education",
    "pendidikan seni visual": "visual arts education",
    "teknologi kejuruteraan": "engineering technology",
    "seni lukis dan seni reka": "art and design",
    "sains dan teknologi makanan": "food science and technology",
    "teknologi maklumat": "information technology",
    "sistem maklumat": "information systems",
    "sains komputer": "computer science",
    "kepintaran buatan": "artificial intelligence",
    "keselamatan siber": "cyber security",
    "sains data": "data science",
    "kejuruteraan awam": "civil engineering",
    "kejuruteraan mekanikal": "mechanical engineering",
    "kejuruteraan elektrik": "electrical engineering",
    "kejuruteraan elektronik": "electronic engineering",
    "kejuruteraan kimia": "chemical engineering",
    "kejuruteraan petroleum": "petroleum engineering",
    "kejuruteraan polimer": "polymer engineering",
    "kejuruteraan bahan": "materials engineering",
    "kejuruteraan perlombongan": "mining engineering",
    "kejuruteraan aeroangkasa": "aerospace engineering",
    "kejuruteraan automotif": "automotive engineering",
    "kejuruteraan bioperubatan": "biomedical engineering",
    "kejuruteraan makanan": "food engineering",
    "teknologi persekitaran": "environmental technology",
    "kesihatan persekitaran": "environmental health",
    "tenaga boleh diperbaharui": "renewable energy",
    "seni bina landskap": "landscape architecture",
    "pengurusan pembinaan": "construction management",
    "teknologi pembinaan": "construction technology",
    "ukur bahan": "quantity surveying",
    "ukur bangunan": "building surveying",
    "pengurusan harta": "property management",
    "pengurusan sumber manusia": "human resource management",
    "pentadbiran perniagaan": "business administration",
    "pengurusan perniagaan": "business administration",
    "pengajian perniagaan": "business studies",
    "perniagaan antarabangsa": "international business",
    "pentadbiran korporat": "corporate administration",
    "pentadbiran awam": "public administration",
    "pengurusan pejabat": "office management",
    "teknologi pejabat": "office technology",
    "pengurusan logistik": "logistics management",
    "pengurusan perladangan": "plantation management",
    "pengurusan operasi": "operations management",
    "pengurusan projek": "project management",
    "pengurusan kualiti": "quality management",
    "pengurusan risiko": "risk management",
    "analisis pelaburan": "investment analysis",
    "kewangan islam": "islamic finance",
    "perbankan islam": "islamic banking",
    "pengajian islam": "islamic studies",
    "bahasa gunaan": "applied language",
    "kerja sosial": "social work",
    "pembangunan manusia": "human development",
    "pengurusan sumber": "resource management",
    "ekonomi sumber": "resource economics",
    "sains kayu": "wood science",
    "teknologi kayu": "wood technology",
    "perlindungan tanaman": "crop protection",
    "sains tanaman": "crop science",
    "perhutanan": "forestry",
    "pertanian": "agriculture",
    "agroteknologi": "agrotechnology",
    "agribisnes": "agribusiness",
    "perniagaantani": "agribusiness",
    "akuakultur": "aquaculture",
    "akuatik": "aquatic",
    "perikanan": "fisheries",
    "bioteknologi": "biotechnology",
    "mikrobiologi": "microbiology",
    "biokimia": "biochemistry",
    "bioperubatan": "biomedical",
    "kejururawatan": "nursing",
    "farmasi": "pharmacy",
    "pergigian": "dentistry",
    "perubatan": "medicine",
    "fisioterapi": "physiotherapy",
    "dietetik": "dietetics",
    "pemakanan": "nutrition",
    "sains sukan": "sports science",
    "kejurulatihan": "coaching",
    "rekreasi": "recreation",
    "kecergasan": "fitness",
    "komunikasi massa": "mass communication",
    "komunikasi": "communication",
    "kewartawanan": "journalism",
    "penyiaran": "broadcasting",
    "pengiklanan": "advertising",
    "perhubungan awam": "public relations",
    "pengajian media": "media studies",
    "media": "media",
    "filem": "film",
    "televisyen": "television",
    "animasi": "animation",
    "fotografi": "photography",
    "fotomedia": "photomedia",
    "muzik": "music",
    "teater": "theatre",
    "drama": "drama",
    "tari": "dance",
    "sastera": "literature",
    "sejarah": "history",
    "geografi": "geography",
    "antropologi": "anthropology",
    "sosiologi": "sociology",
    "psikologi": "psychology",
    "kaunseling": "counseling",
    "bimbingan": "guidance",
    "sains sosial": "social science",
    "sains": "science",
    "matematik": "mathematics",
    "statistik": "statistics",
    "fizik": "physics",
    "kimia": "chemistry",
    "biologi": "biology",
    "geologi": "geology",
    "perakaunan": "accountancy",
    "pengurusan": "management",
    "perniagaan": "business",
    "pentadbiran": "administration",
    "kewangan": "finance",
    "perbankan": "banking",
    "insurans": "insurance",
    "pemasaran": "marketing",
    "ekonomi": "economics",
    "muamalat": "muamalat",
    "undang-undang": "law",
    "syariah": "shariah",
    "pendidikan": "education",
    "bahasa": "language",
    "inggeris": "english",
    "melayu": "malay",
    "arab": "arabic",
    "cina": "chinese",
    "tamil": "tamil",
    "jepun": "japanese",
    "jerman": "german",
    "perancis": "french",
    "itali": "italian",
    "sepanyol": "spanish",
    "reka bentuk grafik": "graphic design",
    "reka bentuk": "design",
    "grafik": "graphic",
    "perindustrian": "industrial",
    "industri": "industrial",
    "dalaman": "interior",
    "fesyen": "fashion",
    "tekstil": "textile",
    "pakaian": "apparel",
    "seramik": "ceramic",
    "percetakan": "printing",
    "seni bina": "architecture",
    "seni": "art",
    "kejuruteraan": "engineering",
    "teknologi": "technology",
    "komputer": "computer",
    "rangkaian": "network",
    "perisian": "software",
    "multimedia": "multimedia",
    "marin": "marine",
    "maritim": "maritime",
    "logistik": "logistics",
    "pengangkutan": "transportation",
    "rantaian bekalan": "supply chain",
    "keusahawanan": "entrepreneurship",
    "pelaburan": "investment",
    "percukaian": "taxation",
    "akaun": "accounting",
    "kreatif": "creative",
    "aeroangkasa": "aerospace",
    "automotif": "automotive",
    "penerbangan": "aviation",
    "hortikultur": "horticulture",
    "perladangan": "plantation",
    "pengajian": "studies",
    "pembangunan": "development",
    "alam sekitar": "environmental",
    "alam bina": "built environment",
    "sukan": "sports",
    "kesihatan": "health",
    "bandar": "town",
    "wilayah": "regional",
    "pembinaan": "construction",
    "hartanah": "real estate",
    "bahan": "materials",
    "dan": "and",
    "dengan": "with",
    "kepujian": "honours",
    "sarjana muda": "bachelor",
    "diploma": "diploma",
    "asasi": "foundation",
    "pra": "pre",
}


def translate(name: str) -> str:
    s = " " + re.sub(r"\s+", " ", name.lower()) + " "
    for ms, en in sorted(GLOSS.items(), key=lambda x: -len(x[0])):
        s = re.sub(r"(?<![a-z])" + re.escape(ms) + r"(?![a-z])", " " + en + " ", s)
    return re.sub(r"\s+", " ", s).strip()


def myupu() -> list[tuple[str, str]]:
    s = BeautifulSoup(open(MYUPU, errors="replace").read(), "lxml")
    sec = s.find(id="uitm")
    out = []
    for a in sec.find_all("a", href=True):
        m = re.match(r"/program/([a-z0-9-]+)/", a["href"])
        if m:
            out.append((m.group(1).split("-")[0].upper(), a.get_text(" ", strip=True)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--threshold", type=float, default=0.8)
    args = ap.parse_args()
    book = json.load(open(BUKU))
    upu2code = {}
    for c, v in book.items():
        cl = v.get("code_line", "")
        codes = re.findall(r"\b([A-Z]{2}\d{3})\b", cl)
        for u in re.findall(r"\bUE\d{7}\b", cl):
            for cc in codes:
                upu2code.setdefault(u, cc)
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    applied = 0
    for upu, malay in myupu():
        code = upu2code.get(upu)
        if not code or code not in book:
            continue
        body = book[code]["requirements"]
        if len(body) < 150 or "Syarat" not in body:
            continue
        eng = translate(malay)
        best, bs = None, 0.0
        for o in db.offerings.find({"_id": {"$regex": "^uitm/"}}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
            if rq.get("academic_requirement"):
                continue
            n = d.get("program_name") or ""
            sc = score_strict(eng, n)
            if sc > bs:
                best, bs = o, sc
        if not best or bs < args.threshold:
            continue
        print(f"{upu} {code} {bs:.2f} | {malay[:48]} -> {translate(malay)[:60]} | {best['_id'].split('/')[-1][:40]}")
        if args.apply:
            d = best.get("detail") or {}
            rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
            rq = dict(rq)
            rq.update({"academic_requirement": body[:8000],
                       "source_url": f"https://melaka.uitm.edu.my/images/bahagian/hea/UiTM-BUKU-SYARAT-2026.pdf",
                       "source": "uitm_buku_syarat"})
            db.offerings.update_one({"_id": best["_id"]},
                                    {"$set": {"detail.requirements": rq,
                                              "detail.last_updated": "2026-11-30"}})
        applied += 1
    print("applied", applied)


if __name__ == "__main__":
    main()
