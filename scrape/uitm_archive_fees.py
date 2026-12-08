#!/usr/bin/env python3
"""Recover archived UiTM fee PDFs and extract code / Malay name / total."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time

import requests

BEST = json.load(open("/tmp/opencode/uitm_fee_cdx_best.json"))
OUT = "/tmp/opencode/uitm_arch_fees.json"
UA = {"User-Agent": "Mozilla/5.0"}


def main() -> None:
    rows = []
    for code, (ts, orig) in sorted(BEST.items()):
        if code in ("DEGREE", "DIPLOMA"):
            continue
        url = f"https://web.archive.org/web/{ts}id_/{orig}"
        data = None
        for _ in range(3):
            try:
                r = requests.get(url, headers=UA, timeout=60)
                if r.status_code == 200 and r.content[:4] == b"%PDF":
                    data = r.content
                    break
            except Exception:
                time.sleep(1)
        if not data:
            print("fail", code)
            continue
        path = "/tmp/opencode/_arch.pdf"
        open(path, "wb").write(data)
        txt = subprocess.run(["pdftotext", "-layout", path, "-"],
                             capture_output=True, text=True).stdout
        cm = re.search(r"KOD PROGRAM\s*:\s*(\S+)", txt)
        nm = re.search(r"NAMA PROGRAM\s*:\s*(.+)", txt)
        tot = re.findall(r"RM([0-9,]+\.[0-9]{2})", txt)
        if not cm or not nm or not tot:
            print("incomplete", code)
            continue
        rows.append({"code": cm.group(1).strip(),
                     "name_malay": re.sub(r"\s+", " ", nm.group(1)).strip(),
                     "total": float(tot[-1].replace(",", ""))})
        print(code, f"{rows[-1]['total']:9.0f}", rows[-1]["name_malay"][:70])
    json.dump(rows, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("parsed", len(rows))


if __name__ == "__main__":
    main()
