"""Load the site's JSON content into MongoDB.

    python -m app.import_content --data ../transfer/data \
        --catalog ../transfer/catalog.json --derived ../transfer/derived.json

Normally run through `npm run content push` (scripts/content.sh).

Everything is parsed and checked first. Each collection is then built under a
temporary name, verified against the source, and swapped in. --dry-run stops
after the checks.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from pymongo import MongoClient

SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,199}$")
STAGING_SUFFIX = "__staging"


class InvalidContent(Exception):
    pass


def require(condition: object, message: str) -> None:
    if not condition:
        raise InvalidContent(message)


def read(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise InvalidContent(f"{path}: {error}") from error


def check_slug(value: object, where: object) -> str:
    require(isinstance(value, str) and SLUG.match(value), f"{where}: invalid slug {value!r}")
    return value


def digest(documents: list[dict]) -> str:
    """Order-independent fingerprint, used to compare source and database."""
    lines = sorted(json.dumps(d, sort_keys=True, ensure_ascii=False) for d in documents)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


# The same rules as normalizeProgramsList and entrySlug in src/lib/university-detail.ts.
def index_entries(index: object) -> list:
    if isinstance(index, list):
        return index
    if isinstance(index, dict):
        for key in ("programs", "sample_programs"):
            if isinstance(index.get(key), list):
                return index[key]
    return []


def entry_slug(entry: object) -> str:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        return entry.get("slug") or entry.get("program_slug") or ""
    return ""


def load_universities(root: Path, warnings: list[str]) -> tuple[list[dict], list[dict]]:
    universities, offerings = [], {}
    for directory in sorted(p for p in root.iterdir() if p.is_dir()):
        slug = check_slug(directory.name, directory)
        info = read(directory / "info.json")
        require(isinstance(info, dict), f"{slug}/info.json must be an object")
        levels = []
        for level_dir in sorted(p for p in directory.iterdir() if p.is_dir() and p.name != "_meta"):
            level = check_slug(level_dir.name, level_dir)
            index_path = level_dir / "index.json"
            index = read(index_path) if index_path.exists() else None
            details = {
                path.stem: read(path) for path in sorted(level_dir.glob("*.json")) if path.name != "index.json"
            }
            levels.append(
                {"level": level, "index": index, "details": [{"slug": k, "data": v} for k, v in details.items()]}
            )
            for entry in index_entries(index):
                program = entry_slug(entry)
                if not (isinstance(program, str) and SLUG.match(program)):
                    warnings.append(f"{slug}/{level}: entry without a usable slug has no page")
                    continue
                key = f"{slug}/{level}/{program}"
                if key in offerings:  # the site shows the first match
                    warnings.append(f"{key}: listed more than once")
                    continue
                offerings[key] = {"_id": key, "entry": entry, "detail": details.get(program)}
        universities.append({"_id": slug, "info": info, "levels": levels})
    return universities, list(offerings.values())


def build_collections(data: Path, catalog_path: Path, derived_path: Path, warnings: list[str]) -> dict[str, list[dict]]:
    universities, offerings = load_universities(data / "universities", warnings)
    require(universities, "no universities found")
    slugs = {u["_id"] for u in universities}

    institutions = read(data / "institutions.json").get("institutions")
    require(isinstance(institutions, list) and institutions, "institutions.json: no institutions")
    for item in institutions:
        check_slug(item.get("slug"), "institutions.json")
        require(item.get("name"), f"institutions.json: {item['slug']} has no name")

    derived = read(derived_path)
    require(set(derived.get("universityStats", {})) == slugs, "derived data is stale: regenerate it")
    require(derived.get("fieldCounts"), "derived data has no field counts")

    catalog = read(catalog_path)
    require(isinstance(catalog, list) and catalog, "program catalog is empty")
    programmes = []
    for order, program in enumerate(catalog):
        keys = [f"{o['university_slug']}/{o['level']}/{o['program_slug']}" for o in program["offerings"]]
        require(
            all(o["university_slug"] in slugs for o in program["offerings"]),
            f"program catalog is stale: {program['slug']} names an unknown university",
        )
        programmes.append(
            {"_id": check_slug(program["slug"], "catalog"), "order": order, "offering_keys": keys, "data": program}
        )

    posts_index = read(data / "blog" / "index.json").get("posts")
    require(isinstance(posts_index, list) and posts_index, "blog index is empty")
    posts = []
    for summary in posts_index:
        slug = check_slug(summary.get("slug"), "blog index")
        post = read(data / "blog" / f"{slug}.json")
        require(post.get("title") and isinstance(post.get("sections"), list), f"blog/{slug}: missing title or sections")
        posts.append({"_id": slug, "data": post})

    centres_index = read(data / "language-centres" / "index.json").get("centres")
    require(isinstance(centres_index, list) and centres_index, "language centre index is empty")
    centres = []
    for order, summary in enumerate(centres_index):
        slug = check_slug(summary.get("slug"), "language centre index")
        centre = read(data / "language-centres" / f"{slug}.json")
        require(centre.get("name"), f"language-centres/{slug}: no name")
        centres.append({"_id": slug, "order": order, "data": centre})

    summaries = [{k: v for k, v in p.items() if k != "offerings"} for p in catalog]
    offered_by = {o["university_slug"] for p in catalog for o in p["offerings"]}
    content = {
        "institutions": institutions,
        "derived": derived,
        "catalog": {"programs": summaries, "universityCount": len(offered_by)},
        "blog_index": posts_index,
        "language_centre_index": centres_index,
    }
    collections = {
        "universities": universities,
        "offerings": offerings,
        "programmes": programmes,
        "blog_posts": posts,
        "language_centres": centres,
    }
    meta = {
        "importedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "counts": {name: len(documents) for name, documents in collections.items()},
    }
    collections["content"] = [{"_id": k, "data": v} for k, v in {**content, "meta": meta}.items()]
    return collections


def write(db, collections: dict[str, list[dict]]) -> None:
    # Stage and verify everything before touching the live collections.
    for name, documents in collections.items():
        staging = db[name + STAGING_SUFFIX]
        staging.drop()
        staging.insert_many(documents)
        if name == "programmes":
            staging.create_index("offering_keys")
        require(digest(list(staging.find())) == digest(documents), f"{name}: database does not match source")
    # "content" holds the meta record, so it goes last.
    for name in sorted(collections, key=lambda n: n == "content"):
        db[name + STAGING_SUFFIX].rename(name, dropTarget=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, required=True, help="content folder, as written by app.export_content")
    parser.add_argument("--catalog", type=Path, required=True, help="output of scripts/build-program-catalog.mjs")
    parser.add_argument("--derived", type=Path, required=True, help="output of `npm run derived`")
    parser.add_argument("--dry-run", action="store_true", help="check the files only")
    args = parser.parse_args()

    warnings: list[str] = []
    try:
        collections = build_collections(args.data, args.catalog, args.derived, warnings)
        if not args.dry_run:
            client = MongoClient(os.environ.get("MONGODB_URI", "mongodb://127.0.0.1:27017"), serverSelectionTimeoutMS=5000)
            write(client[os.environ.get("MONGODB_DB", "studentsuni")], collections)
    except InvalidContent as error:
        print(f"Import stopped: {error}", file=sys.stderr)
        return 1
    for warning in warnings:
        print(f"warning: {warning}")
    for name, documents in collections.items():
        print(f"{name:18} {len(documents):6}")
    print("checked only, nothing written" if args.dry_run else "imported and verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
