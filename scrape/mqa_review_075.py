#!/usr/bin/env python3
"""Collect reviewed 0.75-0.85 MQA candidates (current name + alias)."""
from __future__ import annotations

import json
import re
import sys
import os

from pymongo import MongoClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from match import score_strict, distinctive, level_of  # noqa: E402
from mqa_alias_match import rows_for, IDS, uitm_ids  # noqa: E402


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
    ids = dict(IDS)
    ids["uitm"] = uitm_ids()
    out = []
    for slug, idlist in ids.items():
        rows = []
        for i in idlist:
            try:
                rows += rows_for(i)
            except Exception:
                pass
        if not rows:
            continue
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
            if best and 0.75 <= bs < 0.85 and (contained(n, best[0]) or (best[1] and contained(n, best[1]))):
                out.append({"id": o["_id"], "name": n, "score": round(bs, 2),
                            "program": best[0], "alias": best[1], "code": best[2]})
    json.dump(out, open("/tmp/opencode/mqa_review.json", "w"), ensure_ascii=False, indent=1)
    print("candidates", len(out))
    for x in out[:40]:
        print(x["score"], x["code"], "|", x["name"][:45], "||", x["program"][:45])


if __name__ == "__main__":
    main()
