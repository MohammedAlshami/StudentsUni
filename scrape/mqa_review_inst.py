#!/usr/bin/env python3
"""Reviewed 0.70-0.85 candidates from the MQA institution search."""
from __future__ import annotations

import json
import sys
import os

from pymongo import MongoClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from match import score_strict, distinctive, level_of  # noqa: E402
from mqa_institution_search import search, UNIS  # noqa: E402


def contained(a: str, b: str) -> bool:
    if level_of(a) and level_of(b) and level_of(a) != level_of(b):
        return False
    da, db = distinctive(a), distinctive(b)
    if not da or not db:
        return False
    small, big = (da, db) if len(da) <= len(db) else (db, da)
    return len(small) >= 2 and small <= big


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    out = []
    for slug, inst in UNIS.items():
        try:
            rows = search(inst)
        except Exception:
            continue
        for o in db.offerings.find({"_id": {"$regex": "^" + slug + "/"}}):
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
            if best and 0.70 <= bs < 0.85 and (contained(nm, best[0]) or contained(ne, best[0])):
                out.append({"id": o["_id"], "name": nm, "score": round(bs, 2),
                            "program": best[0], "code": best[1]})
    json.dump(out, open("/tmp/opencode/mqa_review_inst.json", "w"), ensure_ascii=False, indent=1)
    print("candidates", len(out))
    for x in out[:50]:
        print(x["score"], x["code"], "|", x["name"][:45], "||", x["program"][:45])


if __name__ == "__main__":
    main()
