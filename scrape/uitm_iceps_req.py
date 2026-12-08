#!/usr/bin/env python3
"""Fill UiTM entry requirements from the official iCEPS per-programme PDFs.

Each PDF is named `<CODE>_<DDMMYYYY>.pdf`; the newest file for a code is used.
Only programmes with an unambiguous code mapping are applied.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import glob

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

BASE = "https://apply-iceps.uitm.edu.my/images/intake_syarat/parttime"
UA = {"User-Agent": "Mozilla/5.0"}

# offering slug -> (directory, programme code)
MAP = {
    "diploma-in-accountancy": ("diploma", "AC110"),
    "diploma-in-accounting-information-system": ("diploma", "AC120"),
    "bachelor-of-accountancy-hons": ("degree", "AC220"),
    "bachelor-of-science-building-surveying-hons": ("degree", "BE249"),
}


def newest(code: str, folder: str) -> str | None:
    for year in ("2026", "2025"):
        url = f"{BASE}/{folder}/{year}/"
        try:
            html = requests.get(url, headers=UA, timeout=60).text
        except Exception:
            continue
        files = re.findall(r"(" + re.escape(code) + r"_\d+\.pdf)", html, re.I)
        if not files:
            continue
        files = sorted(set(files), key=lambda f: int(re.search(r"_(\d+)\.pdf", f).group(1)))
        return url + files[-1]
    return None


OCR_BIN = "/tmp/opencode/ocrroot/usr/bin/tesseract"
OCR_LIB = "/tmp/opencode/ocrroot/usr/lib/x86_64-linux-gnu"
OCR_DATA = "/tmp/opencode/ocrroot/usr/share/tesseract-ocr/4.00/tessdata"


def ocr_pdf(path: str) -> str:
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = OCR_LIB + ":" + env.get("LD_LIBRARY_PATH", "")
    env["TESSDATA_PREFIX"] = OCR_DATA
    exe = OCR_BIN if os.path.exists(OCR_BIN) else "tesseract"
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["pdftoppm", "-r", "300", "-png", path, td + "/p"],
                       capture_output=True)
        out = []
        for img in sorted(glob.glob(td + "/p-*.png")):
            r = subprocess.run([exe, img, img[:-4], "-l", "eng"],
                               capture_output=True, text=True, env=env)
            if os.path.exists(img[:-4] + ".txt"):
                out.append(open(img[:-4] + ".txt", errors="replace").read())
        return " ".join(out)


def pdf_text(url: str) -> str:
    data = requests.get(url, headers=UA, timeout=90).content
    path = "/tmp/opencode/_uitm_req.pdf"
    open(path, "wb").write(data)
    txt = subprocess.run(["pdftotext", "-layout", path, "-"],
                         capture_output=True, text=True).stdout
    if len(txt.strip()) < 80:
        txt = ocr_pdf(path)
    lines = []
    for ln in txt.splitlines():
        s = ln.strip()
        if not s:
            continue
        if re.fullmatch(r"\d+", s) or s.lower().startswith("dikemaskini"):
            continue
        lines.append(s)
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for slug, (folder, code) in MAP.items():
        url = newest(code, folder)
        if not url:
            print(f"{slug}: no {code} pdf")
            continue
        text = pdf_text(url)
        if len(text) < 80:
            print(f"{slug}: short pdf text ({len(text)})")
            continue
        o = db.offerings.find_one({"_id": "uitm/" + ("diploma/" if folder == "diploma" else "undergraduate/") + slug})
        if not o:
            print(f"{slug}: offering not found")
            continue
        d = o.get("detail") or {}
        rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        if rq.get("academic_requirement"):
            continue
        rq = dict(rq)
        rq.update({"academic_requirement": text[:6000], "source_url": url,
                   "source": "uitm_iceps_pdf"})
        print(f"{slug}: {code} {len(text)} chars")
        if args.apply:
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.requirements": rq,
                                              "detail.last_updated": "2026-11-30"}})
        n += 1
    print("applied", n)


if __name__ == "__main__":
    main()
