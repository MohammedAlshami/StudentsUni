#!/usr/bin/env python3
"""Extract per-programme entry requirements from UiTM's BUKU SYARAT 2026 PDF.

The PDF is a two-column table per page (Syarat Am on the left, Syarat Khas on
the right).  Plain text extraction interleaves the columns, so we reconstruct
each column from word coordinates and key the page by the UiTM programme code
that appears beside the programme name.
"""
from __future__ import annotations

import json
import os
import re
import sys

import pdfplumber

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = "/tmp/opencode/uitm_buku.pdf"
OUT = os.path.join(HERE, "_batches", "batch-pub", "uitm_buku.json")

CODE = re.compile(r"\b([A-Z]{2}\d{3})\b")
NAME = re.compile(r"(Sarjana Muda|Diploma|Asasi|Pra Diploma|Sarjana|Doktor)\b", re.I)
NOISE = re.compile(r"^(FAKULTI|Memenuhi Syarat|Nama Program|Bil\b|Am Universiti|"
                   r"Lepasan|Syarat Khas Program|Min$|CGPA|PNGK|MUET|UPU \||Dikemaskini|"
                   r"\d+$|\d+\.\d+ ?/|Band \d)", re.I)


def column_lines(words, lo, hi):
    lines = {}
    for w in words:
        if lo <= w["x0"] < hi:
            k = round(w["top"] / 3)
            lines.setdefault(k, []).append(w)
    out = []
    for k in sorted(lines):
        out.append(" ".join(x["text"] for x in sorted(lines[k], key=lambda z: z["x0"])))
    return out


def clean(lines):
    keep = []
    for ln in lines:
        s = ln.strip()
        if not s or NOISE.match(s):
            continue
        keep.append(s)
    return "\n".join(keep)


def main() -> None:
    data: dict[str, dict] = {}
    multi = 0
    with pdfplumber.open(PDF) as pdf:
        for i, p in enumerate(pdf.pages):
            words = p.extract_words()
            mid = p.width * 0.5
            left = column_lines(words, 0, mid)
            right = column_lines(words, mid, p.width)
            ltxt = "\n".join(left)
            if i < 20 or "Syarat" not in ltxt or "SYARAT" not in "\n".join(right).upper():
                continue
            # pair programme-name lines with the following code line
            pairs = []
            name_buf = []
            for ln in left:
                st = ln.strip()
                if NAME.search(st) and not CODE.search(st):
                    if not name_buf:
                        name_buf = [re.sub(r"^\s*\d+\s*", "", st)]
                    else:
                        name_buf.append(st)
                elif name_buf and CODE.search(st):
                    c = CODE.search(st).group(1)
                    pairs.append((c, " ".join(name_buf)[:160], st))
                    name_buf = []
                elif name_buf and len(name_buf) < 4 and not NOISE.match(st):
                    name_buf.append(st)
            codes = [c for c, _, _ in pairs]
            if not codes:
                continue
            if len(codes) > 1:
                multi += 1
            body = (clean(left) + "\n\nSYARAT KHAS\n" + clean(right)).strip()
            for c, nm, codeline in pairs:
                if c not in data or len(body) > len(data[c]["requirements"]):
                    data[c] = {"code": c, "name_malay": nm, "code_line": codeline,
                               "page": i + 1, "requirements": body}
    json.dump(data, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("codes", len(data), "pages with multiple codes", multi, "->", OUT)
    for c in list(data)[:5]:
        print(c, "|", data[c]["name_malay"][:80])


if __name__ == "__main__":
    main()
