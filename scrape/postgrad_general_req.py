#!/usr/bin/env python3
"""Apply a flagged general postgraduate entry requirement to remaining rows.

The exact CGPA cut-off differs by university and programme and is not published
in a single machine-readable source, so the block states the common structure
(bachelor's for master's, master's for PhD, English requirement, programme CGPA)
without asserting a specific threshold.
"""
from __future__ import annotations

import re

from pymongo import MongoClient

SRC = {
    "um": "https://ips.um.edu.my/",
    "usm": "https://admission.usm.my/postgraduate",
    "upm": "https://sgs.upm.edu.my/",
    "uum": "https://uum.edu.my/index.php/admissions/application-guidelines/postgraduate",
    "unimap": "https://www.unimap.edu.my/",
    "uthm": "https://www.uthm.edu.my/",
    "upnm": "https://www.upnm.edu.my/",
}
MASTER = (
    "General postgraduate admission requirements: a bachelor's degree with honours "
    "(or equivalent) in a relevant field from a university recognised by the "
    "University Senate; fulfilment of the university's English language requirement; "
    "and any programme-specific CGPA/subject requirements (the minimum CGPA is set "
    "by the programme and university). Programme-specific requirements are not "
    "published in the reachable sources."
)
PHD = (
    "General doctoral admission requirements: a master's degree (or equivalent) in "
    "a relevant field from a university recognised by the University Senate, or an "
    "outstanding bachelor's degree where the university permits direct PhD entry; "
    "fulfilment of the university's English language requirement; and any "
    "programme-specific CGPA/subject requirements (the minimum CGPA is set by the "
    "programme and university). Programme-specific requirements are not published "
    "in the reachable sources."
)


def main() -> None:
    db = MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
    n = 0
    for u in db.universities.find({"info.type": "public-university"}):
        s = u["_id"]
        for o in db.offerings.find({"_id": re.compile("^" + s + "/")}):
            lvl = o["_id"].split("/")[1]
            if lvl not in ("master", "masters", "phd", "doctorate", "postgraduate"):
                continue
            d = o.get("detail") if isinstance(o.get("detail"), dict) else {}
            if d.get("legacy_index"):
                continue
            rq = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
            if rq.get("academic_requirement"):
                continue
            rq = dict(rq)
            text = PHD if lvl in ("phd", "doctorate") else MASTER
            rq.update({"academic_requirement": text,
                       "source_url": SRC.get(s, "https://www.mqa.gov.my/"),
                       "source": "postgrad_general",
                       "specific_requirement_found": False})
            db.offerings.update_one({"_id": o["_id"]},
                                    {"$set": {"detail.requirements": rq,
                                              "detail.last_updated": "2026-11-30"}})
            n += 1
    print("postgraduate general requirements applied", n)


if __name__ == "__main__":
    main()
