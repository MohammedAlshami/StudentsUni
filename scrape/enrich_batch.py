#!/usr/bin/env python3
"""Match scraped programme records to DB offerings and produce verified updates.

    python3 scrape/enrich_batch.py 02 qiu unitar um-wales swinburne            # dry run
    python3 scrape/enrich_batch.py 02 qiu unitar um-wales swinburne --apply    # write MongoDB

Rules
-----
* Programme names are matched strictly (level + distinctive tokens); anything
  ambiguous is reported, never guessed.
* Fees are converted to USD and keep their original currency/amount/source.
* A fee is `verified` when two independent sources agree within 5%, or when it
  comes straight from an official university page.
* Programme details (duration, mode, intakes, requirements, MQA) come from
  StudyMalaysia's standardised course pages.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fee_extract import USD_MYR_RATE, RATE_DATE, usd_from_myr  # noqa: E402
from match import score, score_strict  # noqa: E402

FEE_PRIORITY = {
    "official_course_page": 0,
    "official_fee_table": 0,
    "studymalaysia": 1,
    "unienrol_article": 2,
}
AGREE = 0.05  # 5%
BAD_REQ = re.compile(r"All fees are in RM|Refer to Univ|Find Your Ideal Course|Explore Similar Programmes", re.I)
GOOD_REQ = re.compile(r"STPM|UEC|SPM|Diploma|Foundation|A-Level|Bachelor|IELTS|CGPA|Matriculation", re.I)
MQA_RE = re.compile(
    r"\b((?:MQA/(?:FA|PA|SWA|SA|WA)?\s?\d{1,5})"
    r"|(?:[NR]\d?/\d+(?:/\d+)+)"
    r"|(?:KPT/[A-Z0-9()/]+)"
    r"|(?:JPT/[A-Z0-9()/]+))")


def clean_req(t: str | None) -> str | None:
    if not t:
        return t
    for m in ("All fees are in RM", "Explore Similar", "Find Your Ideal Course"):
        i = t.find(m)
        if i > 0:
            t = t[:i]
    i = t.find(" Is ")
    if i > 40:
        t = t[:i]
    return t.strip(" .;,")


def valid_requirements(text: str | None) -> bool:
    return bool(text) and len(text) >= 8 and not BAD_REQ.search(text) and bool(GOOD_REQ.search(text))


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def years(duration: str | None) -> float | None:
    if not duration:
        return None
    low = duration.lower()
    y = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(?:year|yr)", low)
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(?:month|mth)", low)
    sem = re.search(r"([0-9]+)\s*(?:sem|semester)", low)
    if y:
        return float(y.group(1)) + (float(m.group(1)) / 12 if m else 0)
    if m:
        return float(m.group(1)) / 12
    if sem:
        return float(sem.group(1)) / 2
    return None


def parse_requirements(text: str | None) -> dict:
    if not text:
        return {}
    out = {"academic_requirement": text}
    m = re.search(r"(english (?:language )?requirements?.*)$", text, re.I)
    if m and m.start() > 20:
        out["academic_requirement"] = text[:m.start()].strip(" ;,")
        out["english_requirement"] = m.group(1).strip()
    return out


def match_one_to_one(offerings: list[dict], records: list[dict], field_off: str,
                     field_rec: str) -> tuple[dict[int, int], list[dict]]:
    """Return {offering_index: record_index} and unmatched offerings."""
    pairs = []
    for i, o in enumerate(offerings):
        on = o.get(field_off) or ""
        for j, r in enumerate(records):
            sc = score(on, r.get(field_rec) or "")
            if sc >= 0.6:
                pairs.append((sc, i, j))
    pairs.sort(key=lambda x: (-x[0], x[1], x[2]))
    used_o, used_r, mapping = set(), set(), {}
    for sc, i, j in pairs:
        if i in used_o or j in used_r:
            continue
        used_o.add(i)
        used_r.add(j)
        mapping[i] = j
    unmatched = [offerings[i] for i in range(len(offerings)) if i not in mapping]
    return mapping, unmatched


def fee_observations(offering_name: str, sm_rec: dict | None, fee_rows: list[dict],
                     dur_years: float | None) -> list[dict]:
    obs = []
    # StudyMalaysia record fee (if any).
    if sm_rec and sm_rec.get("fees"):
        f = sm_rec["fees"]
        rec_src = sm_rec.get("source") or "studymalaysia"
        rec_basis = f.get("basis") or "total"
        if f.get("local_myr"):
            obs.append({"value": float(f["local_myr"]), "currency": "MYR",
                        "audience": "local", "source": rec_src,
                        "source_url": sm_rec["url"], "basis": rec_basis, "match": 1.0})
        for key, cur, aud in (("international_myr", "MYR", "international"),
                              ("international_usd", "USD", "international")):
            val = f.get(key)
            if val:
                obs.append({"value": float(val), "currency": cur, "audience": aud,
                            "source": "studymalaysia", "source_url": sm_rec["url"],
                            "basis": "total", "match": 1.0})
    # Extra fee rows (UniEnrol article / official tables / official course pages).
    for row in fee_rows:
        sc = score_strict(offering_name, row.get("program") or "")
        if sc < 0.75:
            continue
        # Don't mix online/ODL variants with campus variants.
        a_online = bool(re.search(r"\bonline\b|\bodl\b", offering_name, re.I))
        b_online = bool(re.search(r"\bonline\b|\bodl\b", row.get("program") or "", re.I))
        if a_online != b_online:
            continue
        src = row.get("source", "unknown")
        if row.get("international_usd"):
            obs.append({"value": float(row["international_usd"]), "currency": "USD",
                        "audience": "international", "source": src,
                        "source_url": row.get("source_url"), "basis": "total", "match": sc})
        if row.get("international_myr"):
            obs.append({"value": float(row["international_myr"]), "currency": "MYR",
                        "audience": "international", "source": src,
                        "source_url": row.get("source_url"),
                        "basis": row.get("basis", "total"), "match": sc})
        if row.get("local_myr"):
            obs.append({"value": float(row["local_myr"]), "currency": "MYR",
                        "audience": "local", "source": src,
                        "source_url": row.get("source_url"),
                        "basis": row.get("basis", "total"), "match": sc})
    # Normalise to a USD total. An "annual" fee is multiplied by course length.
    for o in obs:
        base = o["value"] if o["currency"] == "USD" else usd_from_myr(o["value"])
        factor = dur_years if (o.get("basis") == "annual" and dur_years) else 1
        o["usd"] = round(base * factor, 2)
    return obs


def choose_fee(obs: list[dict]) -> dict | None:
    if not obs:
        return None
    # Collapse duplicates from the same source.
    obs = sorted(obs, key=lambda x: (-x.get("match", 0), FEE_PRIORITY.get(x["source"], 9), x["usd"]))
    best = obs[0]
    # Agreement: any other source within 5%.
    agree = [o for o in obs[1:] if o["source"] != best["source"]
             and best["usd"] and abs(o["usd"] - best["usd"]) / best["usd"] <= AGREE]
    conflict = [o for o in obs[1:] if o["source"] != best["source"]
                and best["usd"] and abs(o["usd"] - best["usd"]) / best["usd"] > AGREE]
    official = FEE_PRIORITY.get(best["source"], 9) == 0
    return {
        "best": best,
        "verified": bool(official or agree),
        "agree_with": agree,
        "conflicts": conflict,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("batch")
    ap.add_argument("slugs", nargs="+")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    from pymongo import MongoClient
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    batch_dir = os.path.join(HERE, "_batches", f"batch-{args.batch}")
    sm_dir = os.path.join(batch_dir, "studymalaysia")
    fee_dir = os.path.join(batch_dir, "fees")
    backup_dir = os.path.join(batch_dir, "backup")
    os.makedirs(backup_dir, exist_ok=True)

    report = {"batch": args.batch, "generated_at": now_iso(), "rate": USD_MYR_RATE,
              "rate_date": RATE_DATE, "universities": {}}
    all_updates = []
    calendar_path = os.path.join(batch_dir, "calendar.json")
    calendars = json.load(open(calendar_path)) if os.path.exists(calendar_path) else {}

    for slug in args.slugs:
        sm_path = os.path.join(sm_dir, f"{slug}.json")
        if not os.path.exists(sm_path):
            report["universities"][slug] = {"error": "no StudyMalaysia scrape"}
            continue
        sm = json.load(open(sm_path))
        fee_rows = []
        fp = os.path.join(fee_dir, f"{slug}.json")
        if os.path.exists(fp):
            fee_rows = json.load(open(fp))

        offs = list(db.offerings.find({"_id": re.compile("^" + re.escape(slug) + "/")}))
        offs.sort(key=lambda x: x["_id"])
        # Index entries for programmes that have no detail file.
        uni = db.universities.find_one({"_id": slug}) or {}
        index_names = {}
        for lv in uni.get("levels") or []:
            idx = lv.get("index")
            programs = idx if isinstance(idx, list) else ((idx or {}).get("programs") or [])
            for e in programs:
                if isinstance(e, dict) and e.get("slug"):
                    index_names[e["slug"]] = e
                elif isinstance(e, str):
                    index_names[e] = {"slug": e, "name": e.replace("-", " ").title()}

        def off_name(o):
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            if d.get("program_name"):
                return d["program_name"]
            ent = o.get("entry")
            key = ent.get("slug") if isinstance(ent, dict) else ent
            entry = index_names.get(key or o["_id"].split("/")[-1]) or {}
            return entry.get("name") or (o["_id"].split("/")[-1].replace("-", " ").title())

        name_by_off = {id(o): off_name(o) for o in offs}
        mapping, unmatched = match_one_to_one(
            [{"name": name_by_off[id(o)]} for o in offs], sm, "name", "title")

        updates = []
        skipped = []
        for i, o in enumerate(offs):
            j = mapping.get(i)
            if j is None:
                skipped.append({"id": o["_id"],
                                "name": (o.get("detail") or {}).get("program_name"),
                                "reason": "no StudyMalaysia match"})
                continue
            rec = sm[j]
            detail = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            created = not detail
            if created:
                ent = o.get("entry")
                key = ent.get("slug") if isinstance(ent, dict) else ent
                entry = index_names.get(key or o["_id"].split("/")[-1]) or {}
                folder_level = o["_id"].split("/")[1]
                lv0 = next((lv for lv in (uni.get("levels") or []) if lv.get("level") == folder_level), None) or {}
                lv_idx = lv0.get("index")
                level_name = (lv_idx.get("level") if isinstance(lv_idx, dict) else None) or folder_level
                detail = {
                    "university": (uni.get("info") or {}).get("name") or slug,
                    "university_slug": slug,
                    "level": level_name,
                    "program_name": entry.get("name") or o["_id"].split("/")[-1].replace("-", " ").title(),
                    "field": entry.get("field"),
                    "slug": o["_id"].split("/")[-1],
                }
            update = {"_id": o["_id"], "program": detail.get("program_name"), "created": created,
                      "sm_title": rec["title"], "sources": []}

            # ---- details ----
            details = {}
            if rec.get("duration"):
                details["duration"] = rec["duration"]
            if rec.get("mode"):
                details["mode"] = rec["mode"]
            if rec.get("intakes"):
                details["intakes"] = rec["intakes"]
            mqa = MQA_RE.search(rec.get("mqa") or "")
            if mqa:
                details["accreditation"] = {
                    "mqa_code": mqa.group(1),
                    "awarding_country": rec.get("awarding_country"),
                    "source": rec["url"],
                }
            _rq = clean_req(rec.get("requirements"))
            req = parse_requirements(_rq if valid_requirements(_rq) else None)
            if req:
                old_req = detail.get("requirements")
                merged = dict(old_req) if isinstance(old_req, dict) else {}
                merged.update(req)
                merged["source_url"] = rec["url"]
                details["requirements"] = merged
            if rec.get("curriculum"):
                details["curriculum"] = rec["curriculum"][:4000]

            # ---- fees ----
            dyears = years(rec.get("duration")) or years(detail.get("duration"))
            obs = fee_observations(detail.get("program_name") or rec["title"], rec, fee_rows, dyears)
            intl_obs = [o for o in obs if o.get("audience") == "international"]
            local_obs = [o for o in obs if o.get("audience") == "local"]
            ci = choose_fee(intl_obs)
            cl = choose_fee(local_obs)

            def is_official(c):
                return bool(c) and FEE_PRIORITY.get(c["best"]["source"], 9) == 0

            intl_ok = bool(ci) and (is_official(ci) or ci["verified"])
            local_ok = bool(cl) and is_official(cl)
            chosen = None
            if intl_ok:
                chosen = ci
            elif local_ok:
                chosen = cl
            elif ci:
                chosen = ci
            elif cl:
                chosen = cl

            if chosen:
                best = chosen["best"]
                usd_total = round(best["usd"], 2)
                per_year = round(usd_total / dyears, 2) if dyears else None
                estimate = not (is_official(chosen) or chosen["verified"])
                old = detail.get("fees") or {}
                if estimate and old.get("verified") is True:
                    update["fee_kept_existing"] = old.get("total")
                else:
                    fees = {
                        "currency": "USD",
                        "total": usd_total,
                        "per_year": per_year,
                        "audience": best["audience"],
                        "verified": chosen["verified"],
                        "estimated": estimate,
                        "rate": USD_MYR_RATE,
                        "rate_date": RATE_DATE,
                        "original": {
                            "currency": best["currency"],
                            "amount": round(best["value"], 2),
                            "basis": best.get("basis", "total"),
                            "source_url": best.get("source_url"),
                            "source": best["source"],
                            "audience": best["audience"],
                        },
                        "notes": fee_note(chosen, usd_total, dyears),
                    }
                    if cl:
                        fees["local_total"] = round(cl["best"]["usd"], 2)
                    if ci:
                        fees["international_total"] = round(ci["best"]["usd"], 2)
                    details["fees"] = fees
                    update["fee"] = {
                        "usd_total": usd_total,
                        "audience": best["audience"],
                        "per_year": per_year,
                        "original": fees["original"],
                        "verified": chosen["verified"],
                        "estimated": estimate,
                        "conflicts": [{"source": c["source"], "usd": c["usd"],
                                       "url": c.get("source_url")} for c in chosen["conflicts"]],
                    }
                    if chosen["conflicts"]:
                        update["fee_conflict"] = True

            details["last_updated"] = now_iso()
            update["details"] = details
            update["sources"].append({"url": rec["url"], "publisher": "StudyMalaysia",
                                      "fetched_at": now_iso()})
            updates.append(update)

        report["universities"][slug] = {
            "offerings": len(offs),
            "matched": len(mapping),
            "skipped": skipped,
            "updates": len(updates),
            "fee_verified": sum(1 for u in updates if (u.get("fee") or {}).get("verified")),
            "fee_conflicts": sum(1 for u in updates if u.get("fee_conflict")),
        }
        all_updates.extend(updates)

        if args.apply:
            json.dump([{k: v for k, v in o.items()} for o in offs],
                      open(os.path.join(backup_dir, f"{slug}.json"), "w"),
                      ensure_ascii=False, default=str, indent=1)
            for u in updates:
                if u.get("created"):
                    detail = dict(u["details"])
                    detail["sources"] = (detail.get("sources") or []) + u["sources"]
                    db.offerings.update_one({"_id": u["_id"]}, {"$set": {"detail": detail}})
                else:
                    sets = {f"detail.{k}": v for k, v in u["details"].items()}
                    db.offerings.update_one(
                        {"_id": u["_id"]},
                        {"$set": sets, "$push": {"detail.sources": {"$each": u["sources"]}}},
                    )
            # University-level aggregate.
            apply_university(db, slug, updates)
            if slug in calendars:
                db.universities.update_one(
                    {"_id": slug},
                    {"$set": {"info.academic_calendar": calendars[slug]}})
            print(f"  applied {len(updates)} updates for {slug}")

    out = os.path.join(batch_dir, "report.json")
    json.dump(report, open(out, "w"), ensure_ascii=False, indent=1)
    for slug, r in report["universities"].items():
        print(f"{slug}: {r.get('matched')}/{r.get('offerings')} matched, "
              f"{r.get('fee_verified')} fees verified, {r.get('fee_conflicts')} conflicts, "
              f"{len(r.get('skipped', []))} unmatched")
    print("report:", out)


def fee_note(chosen: dict, usd_total: float, dyears: float | None) -> str:
    best = chosen["best"]
    bits = [f"Fee of {best['value']:,.2f} {best['currency']} "
            f"from {best['source']} ({best.get('source_url')})."]
    if best["currency"] != "USD":
        bits.append(f"Converted at {USD_MYR_RATE} MYR/USD ({RATE_DATE}) to USD {usd_total:,.2f}.")
    if dyears:
        bits.append(f"Based on {dyears:.2f} years.")
    if chosen["agree_with"]:
        bits.append("Confirmed by: " + ", ".join(
            f"{o['source']} ({o['usd']:,.0f} USD)" for o in chosen["agree_with"]) + ".")
    if chosen["conflicts"]:
        bits.append("Conflicting source(s): " + ", ".join(
            f"{o['source']} ({o['usd']:,.0f} USD)" for o in chosen["conflicts"]) + ".")
    return " ".join(bits)


def apply_university(db, slug: str, updates: list[dict]) -> None:
    fees = [u["fee"] for u in updates if u.get("fee")]
    intl = [f["usd_total"] for f in fees
            if f.get("usd_total") and f.get("audience") == "international"]
    local = [f["usd_total"] for f in fees
             if f.get("usd_total") and f.get("audience") == "local"]
    if not intl and not local:
        return
    intakes: list[str] = []
    for u in updates:
        for m in u["details"].get("intakes") or []:
            if m not in intakes:
                intakes.append(m)
    patch = {
        "info.fees.currency": "USD",
        "info.fees.rate": USD_MYR_RATE,
        "info.fees.rate_date": RATE_DATE,
        "info.last_updated": now_iso(),
    }
    if intl:
        patch["info.fees.international_total"] = min(intl)
        patch["info.fees.international_max"] = max(intl)
        patch["info.fees.audience"] = "international"
    if local:
        patch["info.fees.local_total"] = min(local)
        patch["info.fees.local_max"] = max(local)
        if not intl:
            patch["info.fees.audience"] = "local"
    if intakes:
        patch["info.intakes"] = intakes
    db.universities.update_one({"_id": slug}, {"$set": patch})


if __name__ == "__main__":
    main()
