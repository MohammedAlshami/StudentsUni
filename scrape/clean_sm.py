#!/usr/bin/env python3
"""Clean previously scraped StudyMalaysia records without re-fetching."""
import glob, json, os, re, sys

MQA = re.compile(
    r"\b((?:MQA/(?:FA|PA|SWA|SA|WA)?\s?\d{1,5})"
    r"|(?:[NR]\d?/\d+(?:/\d+)+)"
    r"|(?:KPT/[A-Z0-9()/]+)"
    r"|(?:JPT/[A-Z0-9()/]+))")
STOP = re.compile(r"\|\s*(?:Full|Part)[- ]?time|Mode of Study|Study Type|Level of Study|Intakes", re.I)
BAD_REQ = re.compile(r"All fees are in RM|Refer to Univ|Find Your Ideal Course|Explore Similar Programmes", re.I)
GOOD_REQ = re.compile(r"STPM|UEC|SPM|Diploma|Foundation|A-Level|Bachelor|IELTS|CGPA|Matriculation", re.I)


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    for path in glob.glob(os.path.join(root, "batch-*/studymalaysia/*.json")):
        if path.endswith("manifest.json"):
            continue
        try:
            rows = json.load(open(path))
        except Exception:
            continue
        changed = 0
        for r in rows:
            text = (r.get("mqa") or "") + " " + (r.get("title") or "")
            m = MQA.search(text)
            if m and r.get("mqa") != m.group(1):
                r["mqa"] = m.group(1); changed += 1
            dur = r.get("duration")
            if dur:
                d = STOP.split(dur)[0].strip()
                if d != dur:
                    r["duration"] = d; changed += 1
            req = r.get("requirements")
            if req and (BAD_REQ.search(req) or not GOOD_REQ.search(req) or len(req) < 40):
                r["requirements"] = None; changed += 1
        json.dump(rows, open(path, "w"), ensure_ascii=False, indent=1)
        print(f"{path}: {changed} fixes")


if __name__ == "__main__":
    main()
