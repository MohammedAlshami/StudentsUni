"""Read-only content API for the Malaysia2Study website.

Only fixed GET routes exist. Data is written by app.import_content, never over HTTP.
"""

import logging
import os
import secrets
import threading
import time
from typing import Annotated, Any

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Path, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app import coverage

log = logging.getLogger("studentsuni-api")

Slug = Annotated[str, Path(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,199}$")]


class RateLimiter:
    """Fixed one-minute window per key, kept in memory (the service runs one worker)."""

    def __init__(self, limit: int, max_keys: int = 10_000):
        self.limit, self.max_keys = limit, max_keys
        self.window = 0
        self.counts: dict[str, int] = {}
        self.lock = threading.Lock()

    def _roll(self) -> None:
        window = int(time.monotonic() // 60)
        if window != self.window:
            self.window, self.counts = window, {}

    def hit(self, key: str) -> bool:
        """Count one request. False once the key is over its limit."""
        with self.lock:
            self._roll()
            if key not in self.counts and len(self.counts) >= self.max_keys:
                key = "overflow"
            self.counts[key] = self.counts.get(key, 0) + 1
            return self.counts[key] <= self.limit


def create_app(
    database: Any = None,
    api_key: str | None = None,
    requests_per_minute: int | None = None,
    failures_per_minute: int = 20,
) -> FastAPI:
    api_key = api_key if api_key is not None else os.environ.get("API_KEY", "")
    if len(api_key) < 32:
        raise RuntimeError("API_KEY must be set and at least 32 characters long")
    if database is None:
        client: MongoClient = MongoClient(
            os.environ.get("MONGODB_URI", "mongodb://127.0.0.1:27017"),
            serverSelectionTimeoutMS=3000,
            socketTimeoutMS=8000,
            maxPoolSize=10,
        )
        database = client[os.environ.get("MONGODB_DB", "studentsuni")]
    db = database
    per_minute = requests_per_minute or int(os.environ.get("REQUESTS_PER_MINUTE", "3000"))
    traffic = RateLimiter(per_minute)
    failures = RateLimiter(failures_per_minute)

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    @app.exception_handler(PyMongoError)
    def database_unavailable(_request: Request, error: PyMongoError) -> JSONResponse:
        log.error("database error: %s", error)
        return JSONResponse({"detail": "Database unavailable"}, status_code=503)

    def authorise(request: Request, x_api_key: Annotated[str, Header()] = "") -> None:
        if secrets.compare_digest(x_api_key.encode(), api_key.encode()):
            if not traffic.hit("authorised"):
                raise HTTPException(429, "Too many requests", headers={"Retry-After": "60"})
            return
        # Behind the tunnel every connection is local; Cloudflare sets the real address.
        caller = request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "unknown")
        if not failures.hit(caller):
            raise HTTPException(429, "Too many requests", headers={"Retry-After": "60"})
        raise HTTPException(401, "Unauthorized")

    def one(collection: str, key: str, projection: dict | None = None) -> dict:
        document = db[collection].find_one({"_id": key}, projection)
        if document is None:
            raise HTTPException(404, "Not found")
        return document

    @app.get("/healthz")
    def health() -> dict:
        """Unauthenticated, so it reports only whether content can be served."""
        if db["content"].find_one({"_id": "meta"}, {"_id": 1}) is None:
            raise HTTPException(503, "No content imported")
        return {"status": "ok"}

    v1 = APIRouter(prefix="/v1", dependencies=[Depends(authorise)])

    @v1.get("/meta")
    def meta() -> dict:
        return one("content", "meta")["data"]

    @v1.get("/institutions")
    def institutions() -> dict:
        return {"institutions": one("content", "institutions")["data"]}

    @v1.get("/derived")
    def derived() -> dict:
        return one("content", "derived")["data"]

    @v1.get("/universities/{slug}")
    def university(slug: Slug) -> dict:
        document = one("universities", slug)
        return {
            "slug": slug,
            "info": document["info"],
            "levels": [
                {
                    "level": level["level"],
                    "index": level["index"],
                    "details": {d["slug"]: d["data"] for d in level["details"]},
                }
                for level in document["levels"]
            ],
        }

    @v1.get("/universities/{slug}/programmes/{level}/{programme}")
    def programme(slug: Slug, level: Slug, programme: Slug) -> dict:
        offering = one("offerings", f"{slug}/{level}/{programme}")
        info = one("universities", slug, {"info": 1})["info"]
        canonical = db["programmes"].find_one(
            {"offering_keys": offering["_id"]},
            {"data.slug": 1, "data.title": 1, "data.universityCount": 1},
        )
        detail = offering["detail"]
        return {
            "university": {
                "slug": slug,
                "info": info,
                "levels": [
                    {
                        "level": level,
                        "index": [offering["entry"]],
                        "details": {} if detail is None else {programme: detail},
                    }
                ],
            },
            "canonical": canonical["data"] if canonical else None,
        }

    @v1.get("/programmes")
    def programme_catalog() -> dict:
        return one("content", "catalog")["data"]

    @v1.get("/programmes/{slug}")
    def catalog_programme(slug: Slug) -> dict:
        return one("programmes", slug)["data"]

    @v1.get("/blog")
    def blog() -> dict:
        return {"posts": one("content", "blog_index")["data"]}

    @v1.get("/blog/{slug}")
    def blog_post(slug: Slug) -> dict:
        return one("blog_posts", slug)["data"]

    @v1.get("/language-centres")
    def language_centres() -> dict:
        return {"centres": [d["data"] for d in db["language_centres"].find().sort("order", 1).limit(500)]}

    # Registered before the {slug} route; "index" is not a centre.
    @v1.get("/language-centres/index")
    def language_centre_index() -> dict:
        return {"centres": one("content", "language_centre_index")["data"]}

    @v1.get("/language-centres/{slug}")
    def language_centre(slug: Slug) -> dict:
        return one("language_centres", slug)["data"]

    # Admin page: what data each university and programme has.
    @v1.get("/coverage")
    def coverage_summary() -> dict:
        return {"universities": coverage.all_universities(db)}

    @v1.get("/coverage/{slug}")
    def coverage_university(slug: Slug) -> dict:
        found = coverage.university_programmes(db, slug)
        if found is None:
            raise HTTPException(404, "Not found")
        info, programmes = found
        return {"university": coverage.summarise(info, slug, programmes), "programmes": programmes}

    app.include_router(v1)
    return app
