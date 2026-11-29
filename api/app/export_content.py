"""Write the database back out as editable JSON files, in the layout the importer reads.

    python -m app.export_content --out /path/to/empty/folder
"""

import argparse
import json
import os
import sys
from pathlib import Path

from pymongo import MongoClient


def put(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export(db, out: Path) -> None:
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    content = {d["_id"]: d["data"] for d in db["content"].find()}
    if "institutions" not in content:
        raise SystemExit("the database has no content")

    put(out / "institutions.json", {"institutions": content["institutions"]})
    for university in db["universities"].find():
        directory = out / "universities" / university["_id"]
        put(directory / "info.json", university["info"])
        for level in university["levels"]:
            level_dir = directory / level["level"]
            level_dir.mkdir(parents=True, exist_ok=True)
            if level["index"] is not None:
                put(level_dir / "index.json", level["index"])
            for detail in level["details"]:
                put(level_dir / f"{detail['slug']}.json", detail["data"])

    put(out / "blog" / "index.json", {"posts": content["blog_index"]})
    for post in db["blog_posts"].find():
        put(out / "blog" / f"{post['_id']}.json", post["data"])

    put(out / "language-centres" / "index.json", {"centres": content["language_centre_index"]})
    for centre in db["language_centres"].find():
        put(out / "language-centres" / f"{centre['_id']}.json", centre["data"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    client = MongoClient(os.environ.get("MONGODB_URI", "mongodb://127.0.0.1:27017"), serverSelectionTimeoutMS=5000)
    export(client[os.environ.get("MONGODB_DB", "studentsuni")], args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
