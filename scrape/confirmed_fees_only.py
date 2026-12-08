#!/usr/bin/env python3
"""Keep a programme fee only if it cites an official source; otherwise blank it.

    npm run content pull
    python3 scrape/confirmed_fees_only.py content           # dry run
    python3 scrape/confirmed_fees_only.py content --apply   # edit ./content
    npm run content push

The old fee is kept in fees.unverified_previous. Also:
  - fills the fees in scrape/confirmed/<university>.json (read from official sources),
  - fills the UNITEN fees confirmed from UNITEN's programme pages on 2026-12-08,
  - marks the programmes in scrape/confirmed/not_open_to_international/,
  - removes the programmes listed in REMOVE.
Nothing in scrape/confirmed/possible.csv is applied.
"""

import collections
import copy
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

AMOUNTS = ("total", "per_year", "international_total", "per_year_international", "local_total", "per_year_local")
HEADLINE = AMOUNTS[:4]
AGGREGATORS = ("studymalaysia", "easyuni", "maigaedu", "your-uni", "abeereducation", "unienrol", "khutwatuk",
               "afterschool", "credradar", "gouni", "eduadvisor", "quickuni", "wikipedia", "collegedunia")
RATE, RATE_DATE = 4.1222, "2026-11-30"
CONFIRMED = Path(__file__).resolve().parent / "confirmed"
# Degrees to delete: (university, "level/slug").
REMOVE = {("uniten", "diploma/diploma-in-corporate-management-with-tahfiz")}

# International tuition totals in RM, read from each programme's page on uniten.edu.my.
UNITEN = {
    "foundation/foundation-in-accounting": 19800,
    "foundation/foundation-in-computer-science": 19800,
    "foundation/foundation-in-information-technology": 19800,
    "foundation/foundation-in-engineering": 21800,
    "diploma/diploma-in-business-studies": 28800,
    "diploma/diploma-in-digital-business": 28900,
    "diploma/diploma-in-electrical-engineering": 31800,
    "diploma/diploma-in-mechanical-engineering": 31800,
    "diploma/diploma-of-computer-science": 32800,
    "postgraduate/doctor-of-philosophy-in-business-management": 34200,
    "postgraduate/doctor-of-philosophy-in-engineering": 36600,
    "postgraduate/master-of-information-technology": 31100,
}
UNITEN_PAGE = {
    "diploma/diploma-of-computer-science": "diploma/diploma-in-computer-science",
    "postgraduate/doctor-of-philosophy-in-business-management": "postgraduate/doctor-of-philosophy-business-management",
    "postgraduate/doctor-of-philosophy-in-engineering": "postgraduate/doctor-of-philosophy-engineering",
    "postgraduate/master-of-information-technology": "postgraduate/master-in-information-technology-by-coursework-research",
}


def verdict(fees: dict, site_host: str) -> str:
    """'blank' | 'keep' | 'clear: ...'"""
    if fees.get("status") == "legacy_duplicate" or not any(fees.get(k) not in (None, "", 0) for k in HEADLINE):
        return "blank"
    original = fees.get("original") or {}
    notes = str(fees.get("notes") or "")
    source = str(original.get("source") or "")
    if (fees.get("estimated") or source.endswith("_estimate") or source.startswith("reference_")
            or re.match(r"\s*(external|third[- ]party)", notes, re.I) or re.search("unverified|estimated", notes, re.I)):
        return "clear: estimate or unverified"
    # The figure itself is from a third party, even if an official page is also linked.
    names = "|".join(AGGREGATORS)
    if (re.match(rf"\s*({names})", notes, re.I) or re.search(r"third[- ]party (enrolment|platform|site|listing)", notes, re.I)
            or re.search(rf"source:\s*https?://(www\.)?({names})", notes, re.I)):
        return "clear: third-party source"
    url = original.get("source_url") or ""
    if not url:
        found = re.search(r"https?://[^\s)\];,]+", notes)
        url = found.group(0).rstrip(".") if found else ""
    parts = urlparse(url)
    host = parts.netloc.lower()
    if not host:
        return "clear: no source"
    if host == "web.archive.org" or host == "sites.google.com":
        return "clear: university page archived or hosted elsewhere"
    if any(a in host for a in AGGREGATORS) or not (host.endswith((".edu.my", ".gov.my")) or (site_host and site_host in host)):
        return "clear: third-party source"
    if parts.path.strip("/") in ("", "en") and not parts.query:
        return "clear: source is only a homepage"
    return "keep"


def cleared(fees: dict) -> dict:
    old = copy.deepcopy(fees)
    earlier = old.pop("unverified_previous", None)
    history = (earlier if isinstance(earlier, list) else [earlier] if earlier else []) + [old]
    return {"currency": "USD", "total": None, "per_year": None, "notes": "No confirmed fee.",
            "status": "fee_not_confirmed", "unverified_previous": history}


def uniten_fee(key: str, fees: dict) -> dict:
    myr = UNITEN[key]
    url = f"https://www.uniten.edu.my/programme/{UNITEN_PAGE.get(key, key)}/"
    new = cleared(fees)
    new.pop("status")
    new.update(total=round(myr / RATE, 2), rate=RATE, rate_date=RATE_DATE, converted_from_myr=True,
               notes=f"International student tuition: RM{myr:,} total. Source: {url} (accessed 2026-12-08).",
               original={"currency": "MYR", "total": float(myr), "source_url": url, "publisher": "UNITEN"})
    return new


def load(folder: Path, field: str) -> dict:
    return {path.stem: json.loads(path.read_text(encoding="utf-8"))[field] for path in sorted(folder.glob("*.json"))}


def confirmed_fee(entry: dict, fees: dict, publisher: str, checked: str = "2026-12-08") -> dict:
    total, per_year, url = entry.get("total_myr"), entry.get("per_year_myr"), entry["url"]
    amounts = [text for value, text in ((total, f"RM{total or 0:,} total"), (per_year, f"RM{per_year or 0:,} per year")) if value]
    note = f"International student tuition: {', '.join(amounts)}. {entry.get('note') or ''}".strip()
    # The site hides any fee whose note contains these words.
    note = re.sub("unverified|estimated", "indicative", note, flags=re.I)
    original = {"currency": "MYR", "source_url": url, "publisher": publisher}
    new = {"currency": "USD", "total": None, "per_year": None, "rate": RATE, "rate_date": RATE_DATE,
           "converted_from_myr": True, "notes": f"{note} Source: {url} (accessed {checked}).", "original": original}
    for key, value in (("total", total), ("per_year", per_year)):
        if value:
            new[key], original[key] = round(value / RATE, 2), float(value)
    return replaced(new, fees)


def closed_fee(url: str, quote: str, fees: dict) -> dict:
    return replaced({"currency": "USD", "total": None, "per_year": None, "status": "not_open_to_international",
                     "notes": f"{quote} Source: {url} (accessed 2026-12-08)."}, fees)


def replaced(new: dict, fees: dict) -> dict:
    """Put `new` in place of `fees`, keeping the old value in the history. Safe to run twice."""
    if {k: v for k, v in fees.items() if k != "unverified_previous"} == new:
        return fees
    history = cleared(fees)["unverified_previous"]
    history = [old for old in history if any(old.get(k) not in (None, "", 0) for k in AMOUNTS)]
    return {**new, "unverified_previous": history} if history else new


def main(root: Path, apply: bool) -> None:
    counts: collections.Counter = collections.Counter()
    confirmed = load(CONFIRMED, "fees")
    closed = load(CONFIRMED / "not_open_to_international", "records")
    quotes = load(CONFIRMED / "not_open_to_international", "quote")
    seen: set = set()
    for uni in sorted((root / "universities").iterdir()):
        info = json.loads((uni / "info.json").read_text(encoding="utf-8"))
        site = urlparse(info.get("website") or "").netloc.replace("www.", "")
        publisher = info.get("name") or info.get("university") or uni.name
        known = confirmed.get(uni.name, {})
        shut = closed.get(uni.name, {})
        gone = {key for slug, key in REMOVE if slug == uni.name}
        for path in sorted(uni.glob("*/*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            changed = False
            if path.name == "index.json":
                # Some pages read fees written directly on the index entry.
                entries = data.get("programs") if isinstance(data, dict) else data
                for entry in list(entries or []):
                    if not isinstance(entry, dict):
                        continue
                    key = f"{path.parent.name}/{entry.get('slug') or entry.get('program_slug')}"
                    if key in gone:
                        entries.remove(entry)
                        if isinstance(data, dict) and "program_count" in data:
                            data["program_count"] = len(entries)
                        changed = True
                    elif isinstance(entry.get("fees"), dict):
                        old = entry["fees"]
                        if key in known:
                            entry["fees"] = confirmed_fee(known[key], old, publisher)
                        elif key in shut:
                            entry["fees"] = closed_fee(shut[key], quotes[uni.name], old)
                        elif verdict(old, site).startswith("clear"):
                            entry["fees"] = cleared(old)
                        if entry["fees"] != old:
                            counts["index entry updated"] += 1
                            changed = True
            else:
                key = f"{path.parent.name}/{path.stem}"
                if key in gone:
                    counts["removed"] += 1
                    if apply:
                        path.unlink()
                    continue
                fees = data.get("fees") or {}
                result = verdict(fees, site)
                new = fees
                if key in known:
                    new, result = confirmed_fee(known[key], fees, publisher), "filled from a confirmed source"
                elif key in shut:
                    new, result = closed_fee(shut[key], quotes[uni.name], fees), "not open to international students"
                elif uni.name == "uniten" and key in UNITEN and result != "keep":
                    new, result = uniten_fee(key, fees), "filled from UNITEN page"
                elif result.startswith("clear"):
                    new = cleared(fees)
                seen.add((uni.name, key))
                if new != fees:
                    data["fees"], changed = new, True
                counts[result] += 1
            if changed and apply:
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, number in counts.most_common():
        print(f"{number:6}  {name}")
    listed = {(slug, key) for group in (confirmed, closed) for slug, records in group.items() for key in records}
    for slug, key in sorted(listed - seen):
        print(f"  WARNING no such programme: {slug}/{key}")
    print("APPLIED to local files" if apply else "dry run, nothing written")


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--apply" in sys.argv)
