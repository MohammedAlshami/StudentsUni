#!/usr/bin/env python3
"""Parse every archived UiTM fee PDF (retrying failed Wayback captures)."""
from __future__ import annotations

import json
import re
import subprocess
import time

import requests

CDX = "/tmp/opencode/uitm_cdx.json"
OUT = "/tmp/opencode/uitm_arch_all.json"
UA = {"User-Agent": "Mozilla/5.0"}


def main() -> None:
    d = json.load(open(CDX))
    rows = [r for r in d[1:] if "yuran" in r[0].lower() and r[0].lower().endswith(".pdf")]
    # newest first per code
    rows.sort(key=lambda r: r[1], reverse=True)
    parsed: dict[str, dict] = {}
    for orig, ts, st in rows:
        m = re.search(r"yuran_([A-Za-z0-9]+)_", orig)
        if not m:
            continue
        code = m.group(1).upper()
        if code in parsed:
            continue
        urls = [
            f"https://web.archive.org/web/{ts}id_/{orig}",
            f"http://web.archive.org/web/{ts}id_/{orig}",
            f"https://web.archive.org/web/{ts}/{orig}",
        ]
        data = None
        for url in urls:
            try:
                r = requests.get(url, headers=UA, timeout=60)
                if r.status_code == 200 and r.content[:4] == b"%PDF":
                    data = r.content
                    break
            except Exception:
                pass
        if not data:
            print("fail", code, ts)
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
        parsed[code] = {"code": cm.group(1).strip(),
                        "name_malay": re.sub(r"\s+", " ", nm.group(1)).strip(),
                        "total": float(tot[-1].replace(",", "")),
                        "timestamp": ts, "url": orig}
        print(code, f"{parsed[code]['total']:9.0f}", parsed[code]["name_malay"][:65])
    json.dump(list(parsed.values()), open(OUT, "w"), ensure_ascii=False, indent=1)
    print("parsed", len(parsed), "of", len({re.search(r'yuran_([A-Za-z0-9]+)_', r[0]).group(1).upper() for r in rows if re.search(r'yuran_([A-Za-z0-9]+)_', r[0])}))


if __name__ == "__main__":
    main()
