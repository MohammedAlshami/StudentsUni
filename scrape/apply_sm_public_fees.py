#!/usr/bin/env python3
"""Parse public-university StudyMalaysia listing pages (local per-semester fees)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import get, num, USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score_strict  # noqa: E402

LEVELS = re.compile(
    r"(Pre-University/Foundation Studies|Diploma Level|Bachelor'?s Degree Level|"
    r"Masters?\s*(?:&|and)\s*Ph\.?D\.?\s*Level|Masters? Degree Level|"
    r"Doctoral Degree \(Ph\.?D\.?\) Level|Certificate Level)", re.I)


FEE_RE = re.compile(r"([0-9][0-9,]*)\s*/?\s*(Sem|Sems|Course)\b", re.I)


def pick_part(txt: str, level: str) -> str:
    """For 'Master: x / Ph.D: y' fee strings pick the part matching the level."""
    low = (txt or "").lower()
    if "master" in low and ("ph.d" in low or "doctor" in low):
        if level in ("phd", "doctorate"):
            m = re.search(r"(?:ph\.?\s*d[^:/]*:|doctoral[^:/]*:)(.*?)(?:/\s*(?:master|doctor)|$)", txt, re.I)
        else:
            m = re.search(r"(?:master[^:/]*:)(.*?)(?:/\s*(?:ph|doctor)|$)", txt, re.I)
        if m:
            return m.group(1)
    return txt


def extract_fee(txt: str, level: str) -> tuple[float | None, str | None, str]:
    """Return (amount, unit, status). status is 'ok', 'excluded' or 'none'."""
    low = (txt or "").lower()
    if not low:
        return None, None, "none"
    if "contact institution" in low or low.strip().startswith("refer"):
        return None, None, "excluded"
    if "fully funded" in low:
        return None, None, "excluded"
    part = pick_part(txt, level)
    m = FEE_RE.search(part)
    if not m:
        return None, None, "none"
    return float(m.group(1).replace(",", "")), m.group(2).lower(), "ok"


def extract_sems(dur: str, level: str) -> int | None:
    part = pick_part(dur, level)
    m = re.search(r"([0-9]+)\s*(?:-|–|to)?\s*[0-9]*\s*Sem", part, re.I)
    return int(m.group(1)) if m else None


def parse(html: str, url: str) -> list[dict]:
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html, "lxml")
    for t in s(["script", "style"]):
        t.decompose()
    t = re.sub(r"\s+", " ", s.get_text(" ").replace("\xa0", " "))
    rows = []
    for m in re.finditer(r"Local student fees", t):
        s0 = m.start()
        # A course block always starts at the previous "Course details :" marker.
        start = max(t.rfind("Course details :", 0, s0),
                    t.rfind("Compare course in comparison", 0, s0))
        seg = t[start:s0]
        dm = re.search(r"Duration\s+(.{1,70}?)\s+Study mode", seg, re.I)
        if not dm:
            continue
        name_part = seg[:dm.start()]
        lv = list(LEVELS.finditer(name_part))
        name = name_part[lv[-1].end():].strip() if lv else name_part.strip()
        name = re.sub(r"^Course details\s*:\s*", "", name).strip()
        name = name.strip(" #")
        if len(name) < 3:
            continue
        marker = lv[-1].group(1).lower() if lv else ""
        level = "phd" if ("doctoral" in marker or "ph.d" in marker) else (
            "master" if "master" in marker else "")
        post = t[s0:s0 + 320]
        lm = re.search(r"Local student fees\s+(.+?)\s+International student fees", post, re.I)
        im = re.search(r"International student fees\s+(.+?)\s+(?:Compare course|Course details|$)", post, re.I)
        local_raw = lm.group(1) if lm else ""
        intl_raw = im.group(1) if im else ""
        local, unit, _st = extract_fee(local_raw, level)
        intl, intl_unit, _ist = extract_fee(intl_raw, level)
        intl_usd = "usd" in intl_raw.lower()
        sems = extract_sems(dm.group(1), level)
        unit = unit or intl_unit or ""
        if local is not None and "sem" in unit and sems:
            total_local = local * sems
        elif local is not None:
            total_local = local
        else:
            total_local = None
        variants = {}
        for lvl in ("master", "phd"):
            l2, u2, _ = extract_fee(local_raw, lvl)
            i2, _, _ = extract_fee(intl_raw, lvl)
            s2 = extract_sems(dm.group(1), lvl)
            tot = (l2 * s2) if (l2 is not None and s2 and "sem" in (u2 or "")) else l2
            variants[lvl] = {"local": l2, "total": tot, "intl": i2, "sems": s2}
        rows.append({"program": name, "duration_raw": dm.group(1), "sems": sems,
                     "local": local, "unit": unit, "local_total": total_local,
                     "international": intl, "international_usd": intl_usd,
                     "local_raw": local_raw, "intl_raw": intl_raw,
                     "variants": variants, "source_url": url})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("slugs", nargs="+")
    args = ap.parse_args()
    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    outdir = os.path.join(HERE, "_batches", "batch-pub", "fees")
    os.makedirs(outdir, exist_ok=True)
    import json as _json
    probe = {}
    pp = os.path.join(HERE, "_batches", "sm_slugs.json")
    if os.path.exists(pp):
        probe = _json.load(open(pp))
    for slug in args.slugs:
        smslug = probe.get(slug, slug)
        url = f"https://studymalaysia.com/edu/{smslug}/courses/"
        rows = parse(get(url) or "", url)
        json.dump(rows, open(os.path.join(outdir, f"{slug}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"== {slug}: {len(rows)} fee rows")
        if not args.apply or not rows:
            continue
        applied = 0
        for o in db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            n = d.get("program_name")
            if not n or (d.get("fees") or {}).get("total") is not None:
                continue
            cand = [r for r in rows if score_strict(n, r["program"]) >= 0.85
                    and (r["local_total"] is not None or r["international"] is not None)]
            if not cand:
                continue
            r = min(cand, key=lambda x: (x["local_total"] if x["local_total"] is not None
                                         else (x["international"] or 0)))
            lvl = o["_id"].split("/")[1]
            if lvl in ("master", "masters", "phd", "doctorate", "postgraduate"):
                v = (r.get("variants") or {}).get("phd" if lvl in ("phd", "doctorate") else "master") or {}
                if v.get("local") is not None or v.get("intl") is not None:
                    r = dict(r, local=v.get("local"), local_total=v.get("total"),
                             international=v.get("intl"), sems=v.get("sems") or r["sems"])
            intl = r["international"]
            if intl and r.get("international_usd"):
                sems = r["sems"] or 1
                total = intl * sems
                fees = {
                    "currency": "USD", "total": round(total, 2), "per_year": None,
                    "audience": "international", "verified": False, "estimated": True,
                    "original": {"currency": "USD", "amount": total, "basis": "total",
                                 "per_semester": intl, "semesters": sems,
                                 "audience": "international", "source_url": url,
                                 "source": "studymalaysia_listing"},
                    "notes": (f"StudyMalaysia public-university listing: international USD {intl:,.0f}"
                              f"{r['unit'] or ''} x {sems} semesters = USD {total:,.0f} ({url})."),
                }
            elif intl:
                intl_total = intl * r["sems"] if ("sem" in (r["unit"] or "") and r["sems"]) else intl
                intl = intl_total
                usd = usd_from_myr(intl)
                fees = {
                    "currency": "USD", "total": round(usd, 2), "per_year": None,
                    "audience": "international", "verified": False, "estimated": True,
                    "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                    "original": {"currency": "MYR", "amount": intl, "basis": "total",
                                 "audience": "international", "source_url": url,
                                 "source": "studymalaysia_listing"},
                    "notes": (f"StudyMalaysia public-university listing: international RM {intl:,.0f}"
                              f" ({url}). Converted at {USD_MYR_RATE}."),
                }
            else:
                usd = usd_from_myr(r["local_total"])
                fees = {
                    "currency": "USD", "total": round(usd, 2), "per_year": None,
                    "audience": "local", "verified": False, "estimated": True,
                    "rate": USD_MYR_RATE, "rate_date": RATE_DATE,
                    "original": {"currency": "MYR", "amount": r["local_total"], "basis": "total",
                                 "audience": "local", "source_url": url,
                                 "source": "studymalaysia_listing"},
                    "notes": (f"StudyMalaysia public-university listing: local RM {r['local']:,.0f}"
                              f"{r['unit']} x {r['sems']} semesters = RM {r['local_total']:,.0f}"
                              f" ({url}). Converted at {USD_MYR_RATE}."),
                }
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.fees": fees, "detail.last_updated": "2026-11-30"}})
            applied += 1
        print(f"   applied {applied}")


if __name__ == "__main__":
    main()
