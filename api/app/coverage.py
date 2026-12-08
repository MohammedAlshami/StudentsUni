"""Data coverage per university and programme, for the site's admin page.

Counts what each programme has: duration/mode/intakes, an official fee, entry
requirements (programme-specific or only the university's general rules), an
English requirement and an MQA code.
"""

import re
from typing import Any
from urllib.parse import urlparse

ESTIMATE_NOTE = re.compile("unverified|estimated", re.I)
ESTIMATE_SOURCES = {"aggregator_estimate", "median_estimate", "uitm_credit_estimate"}
NOT_REQUIREMENT = {"source_url", "source", "code", "specific_requirement_found"}
GENERAL_SOURCES = {"uitm_buku_syarat", "bkpa_upu_general"}
USD_PER_MYR = 1 / 4.1222
FIELDS = ("basics", "fee", "requirements", "english", "mqa")


def _fee(fees: dict, website_host: str) -> tuple[str, bool]:
    """('official' | 'third_party' | 'none', looks_wrong)."""
    if ESTIMATE_NOTE.search(fees.get("notes") or ""):
        return "none", False
    amount = next((fees.get(k) for k in ("total", "international_total", "per_year", "per_year_international") if fees.get(k) not in (None, "", 0)), None)
    if amount is None:
        return "none", False
    original = fees.get("original") or {}
    try:
        usd = float(fees.get("total") or fees.get("international_total") or amount)
        usd = usd if fees.get("currency") == "USD" else usd * USD_PER_MYR
        odd = usd < 100 or usd > 150_000
    except (TypeError, ValueError):
        odd = False
    if fees.get("estimated") or original.get("source") in ESTIMATE_SOURCES:
        return "third_party", odd
    host = urlparse(original.get("source_url") or "").netloc
    official = host.endswith((".edu.my", ".gov.my")) or bool(website_host and website_host in host)
    return ("official" if official else "third_party"), odd


def _requirements(req: Any) -> str:
    """'specific' | 'general' | 'none'."""
    if not isinstance(req, dict):
        return "specific" if req else "none"
    if not any(v for k, v in req.items() if k not in NOT_REQUIREMENT):
        return "none"
    source = str(req.get("source") or "")
    if "general" in source or source in GENERAL_SOURCES or req.get("specific_requirement_found") is False:
        return "general"
    return "specific"


def programme_status(detail: dict | None, website_host: str) -> dict:
    d = detail if isinstance(detail, dict) else {}
    req = d.get("requirements")
    fee, odd = _fee(d.get("fees") or {}, website_host)
    accreditation = d.get("accreditation")
    return {
        "detail": bool(d),
        "basics": bool(d.get("duration") and d.get("mode") and d.get("intakes")),
        "fee": fee,
        "fee_odd": odd,
        "requirements": _requirements(req),
        "english": bool(isinstance(req, dict) and req.get("english_requirement")),
        "mqa": bool(isinstance(accreditation, dict) and accreditation.get("mqa_code")),
    }


def _complete(p: dict) -> dict:
    return {
        "basics": p["basics"],
        "fee": p["fee"] == "official",
        "requirements": p["requirements"] == "specific",
        "english": p["english"],
        "mqa": p["mqa"],
    }


def _entries(levels: list) -> list[tuple[str, str, str]]:
    out = []
    for level in levels or []:
        index = level.get("index")
        items = index.get("programs") if isinstance(index, dict) else index
        for item in items or []:
            slug = item if isinstance(item, str) else (item.get("slug") or item.get("program_slug") or "")
            name = item if isinstance(item, str) else (item.get("name") or item.get("program_name") or slug)
            if slug:
                out.append((level["level"], slug, name))
    return out


def university_programmes(db, slug: str) -> tuple[dict, list[dict]] | None:
    document = db["universities"].find_one({"_id": slug}, {"info": 1, "levels.level": 1, "levels.index": 1})
    if document is None:
        return None
    info = document.get("info") or {}
    host = urlparse(info.get("website") or "").netloc.replace("www.", "")
    offerings = {
        o["_id"]: o.get("detail")
        for o in db["offerings"].find({"_id": {"$regex": f"^{re.escape(slug)}/"}}, {"detail": 1})
        if ((o.get("detail") or {}).get("fees") or {}).get("status") != "legacy_duplicate"
    }
    names = {f"{slug}/{lv}/{ps}": (lv, ps, name) for lv, ps, name in _entries(document.get("levels"))}
    for key, detail in offerings.items():
        if key not in names:
            _, lv, ps = key.split("/", 2)
            names[key] = (lv, ps, (detail or {}).get("program_name") or ps)
    programmes = []
    for key, (level, ps, name) in sorted(names.items(), key=lambda kv: (kv[1][0], kv[1][2])):
        detail = offerings.get(key)
        name = (detail or {}).get("program_name") or name
        programmes.append({"slug": ps, "level": level, "name": name, **programme_status(detail, host)})
    return info, programmes


def summarise(info: dict, slug: str, programmes: list[dict]) -> dict:
    n = len(programmes)
    done = [_complete(p) for p in programmes]
    have = {f: sum(1 for c in done if c[f]) for f in FIELDS}
    return {
        "slug": slug,
        "name": info.get("name") or info.get("university") or slug,
        "abbr": info.get("abbr") or info.get("abbreviation"),
        "type": info.get("type"),
        "state": info.get("state"),
        "website": info.get("website"),
        "programmes": n,
        "complete_programmes": sum(1 for c in done if all(c.values())),
        "have": have,
        "fee_third_party": sum(1 for p in programmes if p["fee"] == "third_party"),
        "fee_odd": sum(1 for p in programmes if p["fee_odd"]),
        "requirements_general": sum(1 for p in programmes if p["requirements"] == "general"),
        "no_detail": sum(1 for p in programmes if not p["detail"]),
        "percent": round(100 * sum(have.values()) / (len(FIELDS) * n)) if n else 0,
    }


def all_universities(db) -> list[dict]:
    rows = []
    for document in db["universities"].find({}, {"_id": 1}).sort("_id", 1):
        found = university_programmes(db, document["_id"])
        if found:
            rows.append(summarise(found[0], document["_id"], found[1]))
    return rows
