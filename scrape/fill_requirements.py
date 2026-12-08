#!/usr/bin/env python3
"""Fill missing entry requirements for public-university offerings.

`enrich_batch.py` maps each StudyMalaysia record to at most one offering, so
duplicate programme names (multiple campuses/variants) leave some offerings
without requirements even though a matching record exists.  This pass fills
those independently, accepting only high-confidence name matches.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from enrich_batch import clean_req, parse_requirements, valid_requirements  # noqa: E402
from match import score_strict  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--threshold", type=float, default=0.85)
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    total = 0
    for path in sorted(glob.glob(os.path.join(HERE, "_batches", "batch-pub", "studymalaysia", "*.json"))):
        slug = os.path.basename(path)[:-5]
        if slug == "manifest":
            continue
        recs = json.load(open(path))
        recs = [r for r in recs if r.get("requirements") and r.get("title")]
        if not recs:
            continue
        filled = 0
        for o in db.offerings.find({"_id": {"$regex": "^" + slug + "/"}}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            if d.get("legacy_index"):
                continue
            rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
            if rq.get("academic_requirement"):
                continue
            n = d.get("program_name") or ""
            n_en = d.get("program_name_en") or ""
            if not n and not n_en:
                continue
            best, bs = None, 0.0
            for r in recs:
                sc = max(score_strict(n, r["title"]), score_strict(n_en, r["title"]))
                if sc > bs:
                    best, bs = r, sc
            if not best or bs < args.threshold:
                continue
            text = clean_req(best.get("requirements"))
            if not valid_requirements(text):
                continue
            req = parse_requirements(text)
            req["source_url"] = best["url"]
            req["source"] = "studymalaysia"
            rq = dict(rq)
            rq.update(req)
            if args.apply:
                db.offerings.update_one({"_id": o["_id"]},
                                        {"$set": {"detail.requirements": rq,
                                                  "detail.last_updated": "2026-11-30"}})
            filled += 1
        if filled:
            print(f"{slug}: {filled} requirements filled")
        total += filled
    print("total", total)


if __name__ == "__main__":
    main()
