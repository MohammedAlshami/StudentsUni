#!/usr/bin/env python3
"""Apply the enriched MongoDB fields onto a freshly pulled content/ export.

Only enrichment fields are copied; newer content fields (localisation, new
programmes, ordering) are preserved. Existing sources are unioned by URL.

    python3 scrape/sync_content.py --dry-run
    python3 scrape/sync_content.py
"""
from __future__ import annotations

import argparse
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONTENT = os.path.join(ROOT, "content")

INFO_FIELDS = ("fees", "academic_calendar", "intakes", "last_updated", "website")
DETAIL_FIELDS = ("fees", "duration", "mode", "intakes", "requirements",
                 "accreditation", "curriculum", "last_updated")


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def save(p, obj):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def merge_sources(old, new):
    out = []
    seen = set()
    for s in (old or []) + (new or []):
        if not isinstance(s, dict):
            continue
        key = s.get("url") or json.dumps(s, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        out.append(s)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]

    private = {u["_id"] for u in db.universities.find(
        {"info.type": {"$in": ["private-university", "private-university-college"]}},
        {"_id": 1})}
    stats = {"info": 0, "details": 0, "skipped": 0}
    for info_path in sorted(glob.glob(os.path.join(CONTENT, "universities", "*", "info.json"))):
        slug = os.path.basename(os.path.dirname(info_path))
        # include public universities as well
        pass
        doc = db.universities.find_one({"_id": slug})
        if not doc:
            continue
        info = load(info_path)
        before = json.dumps(info, sort_keys=True)
        for k in INFO_FIELDS:
            if k in doc.get("info", {}) and doc["info"][k] not in (None, {}, []):
                info[k] = doc["info"][k]
        if json.dumps(info, sort_keys=True) != before:
            stats["info"] += 1
            if not args.dry_run:
                save(info_path, info)

        for detail_path in glob.glob(os.path.join(CONTENT, "universities", slug, "*", "*.json")):
            if os.path.basename(detail_path) == "index.json":
                continue
            level = os.path.basename(os.path.dirname(detail_path))
            program = os.path.basename(detail_path)[:-5]
            off = db.offerings.find_one({"_id": f"{slug}/{level}/{program}"})
            if not off or not isinstance(off.get("detail"), dict):
                continue
            data = load(detail_path)
            before = json.dumps(data, sort_keys=True)
            src = off["detail"]
            for k in DETAIL_FIELDS:
                if k in src and src[k] not in (None, {}, []):
                    if k == "requirements" and isinstance(data.get(k), dict) and isinstance(src[k], dict):
                        merged = dict(data[k])
                        merged.update(src[k])
                        data[k] = merged
                    else:
                        data[k] = src[k]
            data["sources"] = merge_sources(data.get("sources"), src.get("sources"))
            if json.dumps(data, sort_keys=True) != before:
                stats["details"] += 1
                if not args.dry_run:
                    save(detail_path, data)
    # Create detail files that the export lacks (index-only programmes).
    if not args.dry_run:
        for slug in sorted(u["_id"] for u in db.universities.find({}, {"_id": 1})):
            uni = db.universities.find_one({"_id": slug}) or {}
            for off in db.offerings.find({"_id": __import__("re").compile("^" + __import__("re").escape(slug) + "/")}):
                parts = off["_id"].split("/")
                if len(parts) != 3:
                    continue
                _, level, program = parts
                d = off.get("detail")
                if not isinstance(d, dict):
                    continue
                path = os.path.join(CONTENT, "universities", slug, level, program + ".json")
                if os.path.exists(path):
                    continue
                os.makedirs(os.path.dirname(path), exist_ok=True)
                save(path, d)
                stats["details"] += 1

    print(json.dumps(stats))


if __name__ == "__main__":
    main()
