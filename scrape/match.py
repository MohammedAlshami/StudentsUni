"""Strict programme-name matching for fee/detail enrichment.

The failure mode we must avoid is attaching one programme's fee to another
(bachelor vs master, civil vs chemical engineering). So matching is deliberately
conservative:

  * level words must agree (bachelor/master/doctor/diploma/foundation/certificate)
  * honours/hons and filler words are stripped
  * the remaining *distinctive* tokens must overlap strongly
  * exact normalised names win
  * anything below the threshold is reported, not guessed
"""
from __future__ import annotations

import re

LEVEL_PATTERNS = [
    ("foundation", r"foundation|pre-?u(niversity)?|asasi|matriculation"),
    ("diploma", r"diploma|advanced diploma"),
    ("bachelor", r"bachelor|\bb\.?sc|\bb\.?a\b|\bbba\b|\bbeng\b|\bb\.?eng\b|undergraduate"),
    ("master", r"master|mba|msc|m\.?sc|ma\b|postgraduate"),
    ("doctor", r"doctor|ph\.?d|doctoral|dba"),
    ("certificate", r"certificate|acca foundation"),
    ("professional", r"acca|professional qualification"),
]

# Words that carry no programme identity.
FILLER = {
    "bachelor", "bachelors", "master", "masters", "doctor", "doctorate", "doctoral",
    "philosophy", "phd", "dba", "diploma", "advanced", "foundation", "certificate",
    "studies", "study", "programme", "program", "course", "degree", "undergraduate",
    "postgraduate", "honours", "honors", "hons", "honour", "honor", "of", "in", "with", "and", "the",
    "for", "a", "an", "by", "on", "at", "major", "majoring", "specialisation", "specialization", "specializing", "specialising",
    "university", "college", "full", "time",
    "part", "onsite", "online", "odl", "hons.", "language", "languages", "research",
}


def level_of(name: str) -> str | None:
    low = (name or "").lower()
    low = re.sub(r"[.\-]", "", low)
    # Order matters: "Doctor of Philosophy" must not be caught by "philosophy" alone,
    # and "Bachelor of ..." before generic words.
    for level, pat in LEVEL_PATTERNS:
        if re.search(pat, low):
            return level
    return None


EXPAND = {
    "bba": "business administration",
    "mba": "business administration",
    "bsc": "science",
    "msc": "science",
    "ba": "arts",
    "ma": "arts",
    "beng": "engineering",
    "meng": "engineering",
    "dba": "business administration",
    "phd": "doctor philosophy",
    "tesol": "teaching english speakers other languages",
    "ict": "information communication technology",
    "it": "information technology",
    "cs": "computer science",
    "ai": "artificial intelligence",
    "accountancy": "accounting",
    "counselling": "counseling",
    "behaviour": "behavior",
    "organisation": "organization",
    "centre": "center",
    "defence": "defense",
    "licence": "license",
    "jewellery": "jewelry",
}


def base(name: str) -> str:
    s = (name or "").lower().replace("*", " ")
    s = re.sub(r"\b([a-z])\.([a-z])\.([a-z])\.", r"\1\2\3", s)
    s = re.sub(r"\b([a-z])\.([a-z])\.", r"\1\2", s)
    s = re.sub(r"\b([a-z])\.([a-z]{2,})", r"\1\2", s)
    s = re.sub(r"\b([a-z])\.([a-z])(?![a-z])", r"\1\2", s)
    s = s.replace("&", " and ")
    s = re.sub(r"ph\.?\s*d\.?", "phd", s)
    s = re.sub(r"\((?:hons?|honours)\)", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    toks = s.split()
    out = []
    for t in toks:
        out.extend(EXPAND.get(t, t).split())
    return re.sub(r"\s+", " ", " ".join(out)).strip()


def stem(t: str) -> str:
    """Light plural/gerund stemming that keeps word stems intact.

    The previous version stripped "es"/"ies" too early, so "resources" became
    "resourc" and "fisheries" became "fisher", breaking obvious matches.
    """
    if len(t) <= 3:
        return t
    if t.endswith("ies"):
        return t[:-3] + "y"
    if t.endswith("es"):
        return t[:-1]
    if t.endswith("s") and not t.endswith("ss"):
        return t[:-1]
    for suf in ("ations", "ation", "ings", "ing"):
        if len(t) > len(suf) + 3 and t.endswith(suf):
            return t[:-len(suf)]
    return t


def distinctive(name: str) -> set[str]:
    toks = [stem(t) for t in base(name).split()]
    return {t for t in toks if t and t not in FILLER and len(t) > 1}


def exact(name: str) -> str:
    return base(name)


def score(a: str, b: str) -> float:
    """0..1 confidence that two programme names are the same programme."""
    if not a or not b:
        return 0.0
    if level_of(a) and level_of(b) and level_of(a) != level_of(b):
        return 0.0
    ea, eb = exact(a), exact(b)
    if ea == eb:
        return 1.0
    da, db = distinctive(a), distinctive(b)
    if not da or not db:
        return 0.0
    inter = da & db
    jac = len(inter) / len(da | db)
    con = len(inter) / min(len(da), len(db))
    # The distinctive-token containment matters most, but penalise extras.
    return round(max(jac, con * 0.85), 3)


def best(candidates: list[str], targets: list[str], used: set[int] | None = None,
         threshold: float = 0.6) -> tuple[int | None, float]:
    """Greedy best match of one candidate against unused targets."""
    used = used or set()
    bi, bs = None, 0.0
    for i, t in enumerate(targets):
        if i in used:
            continue
        sc = score(candidates[0] if isinstance(candidates, list) else candidates, t)
        if sc > bs:
            bi, bs = i, sc
    if bs < threshold:
        return None, bs
    return bi, bs


def score_strict(a: str, b: str) -> float:
    """Jaccard on distinctive tokens only. Used for attaching fees to a course."""
    if not a or not b:
        return 0.0
    if level_of(a) and level_of(b) and level_of(a) != level_of(b):
        return 0.0
    if exact(a) == exact(b):
        return 1.0
    da, db = distinctive(a), distinctive(b)
    if not da or not db:
        return 0.0
    return round(len(da & db) / len(da | db), 3)
