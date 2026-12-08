"""Runs against a real MongoDB, in a throwaway database that is dropped afterwards."""

import json
import os
import re
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.export_content import export
from app.import_content import InvalidContent, build_collections, digest, write
from app.main import create_app

KEY = "k" * 40
AUTH = {"x-api-key": KEY}
CONTENT_ROUTES = [
    "/v1/meta",
    "/v1/institutions",
    "/v1/derived",
    "/v1/universities/x",
    "/v1/universities/x/programmes/x/x",
    "/v1/programmes",
    "/v1/programmes/x",
    "/v1/blog",
    "/v1/blog/x",
    "/v1/language-centres",
    "/v1/language-centres/index",
    "/v1/language-centres/x",
    "/v1/coverage",
    "/v1/coverage/x",
]


def put(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def fixture(root: Path) -> tuple[Path, Path, Path]:
    data = root / "data"
    uni = data / "universities" / "uni-a"
    put(uni / "info.json", {"name": "Uni A"})
    put(uni / "diploma" / "index.json", {"programs": [{"slug": "it", "field": "computing"}, "art", {"name": "no slug"}]})
    put(uni / "diploma" / "it.json", {"program_name": "IT"})
    put(data / "institutions.json", {"institutions": [{"slug": "uni-a", "name": "Uni A"}]})
    put(data / "blog" / "index.json", {"posts": [{"slug": "hello", "title": "Hello"}]})
    put(data / "blog" / "hello.json", {"title": "Hello", "sections": []})
    put(data / "language-centres" / "index.json", {"centres": [{"slug": "centre-a"}]})
    put(data / "language-centres" / "centre-a.json", {"slug": "centre-a", "name": "Centre A"})
    offering = {"university_slug": "uni-a", "level": "diploma", "program_slug": "it"}
    put(root / "catalog.json", [{"slug": "it", "title": "It", "universityCount": 1, "offerings": [offering]}])
    put(root / "derived.json", {"universityStats": {"uni-a": {}}, "fieldCounts": {"comput": 1}})
    return data, root / "catalog.json", root / "derived.json"


@pytest.fixture(scope="module")
def database(tmp_path_factory):
    client = MongoClient(os.environ.get("TEST_MONGODB_URI", "mongodb://127.0.0.1:27017"), serverSelectionTimeoutMS=3000)
    name = f"studentsuni_test_{uuid.uuid4().hex[:8]}"
    paths = fixture(tmp_path_factory.mktemp("content"))
    write(client[name], build_collections(*paths, warnings=[]))
    yield client[name]
    client.drop_database(name)


def client_for(database, **options) -> TestClient:
    return TestClient(create_app(database=database, api_key=KEY, **options))


def test_every_content_route_needs_the_key(database):
    client = client_for(database, failures_per_minute=1000)
    for path in CONTENT_ROUTES:
        assert client.get(path).status_code == 401, path
        assert client.get(path, headers={"x-api-key": "wrong"}).status_code == 401, path
        assert client.get(path, headers=AUTH).status_code != 401, path


def test_route_list_is_complete(database):
    # With docs disabled, build the schema directly to find every registered route.
    paths = set(client_for(database).app.openapi()["paths"]) - {"/healthz"}
    shaped = {re.sub(r"\{[a-z]+\}", "x", path) for path in paths}
    assert shaped == set(CONTENT_ROUTES)


def test_only_get_is_allowed_and_docs_are_off(database):
    client = client_for(database)
    for method in ("post", "put", "patch", "delete"):
        assert getattr(client, method)("/v1/institutions", headers=AUTH).status_code == 405
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404


def test_content(database):
    client = client_for(database)
    get = lambda path: client.get(path, headers=AUTH)
    assert client.get("/healthz").json() == {"status": "ok"}
    assert get("/v1/institutions").json()["institutions"][0]["name"] == "Uni A"
    assert get("/v1/universities/uni-a").json()["levels"][0]["details"]["it"] == {"program_name": "IT"}
    page = get("/v1/universities/uni-a/programmes/diploma/it").json()
    assert page["university"]["levels"][0]["index"] == [{"slug": "it", "field": "computing"}]
    assert page["canonical"] == {"slug": "it", "title": "It", "universityCount": 1}
    assert get("/v1/universities/uni-a/programmes/diploma/art").json()["canonical"] is None
    assert get("/v1/programmes").json()["universityCount"] == 1
    assert get("/v1/programmes/it").status_code == 200
    assert get("/v1/blog/hello").json()["title"] == "Hello"
    assert get("/v1/language-centres").json()["centres"][0]["name"] == "Centre A"
    assert get("/v1/language-centres/index").json() == {"centres": [{"slug": "centre-a"}]}
    summary = get("/v1/coverage").json()["universities"]
    assert [(u["slug"], u["programmes"]) for u in summary] == [("uni-a", 2)]
    uni = get("/v1/coverage/uni-a").json()
    assert {p["slug"]: p["detail"] for p in uni["programmes"]} == {"it": True, "art": False}
    assert uni["university"]["percent"] == 0
    assert get("/v1/coverage/nope").status_code == 404


def test_missing_and_malformed_slugs(database):
    client = client_for(database)
    assert client.get("/v1/blog/nope", headers=AUTH).status_code == 404
    for bad in ("%24where", "a.b", "-a", "a" * 201):
        assert client.get(f"/v1/universities/{bad}", headers=AUTH).status_code == 422, bad


def test_rate_limits(database):
    client = client_for(database, requests_per_minute=2, failures_per_minute=2)
    assert [client.get("/v1/meta", headers=AUTH).status_code for _ in range(3)] == [200, 200, 429]
    assert [client.get("/v1/meta").status_code for _ in range(3)] == [401, 401, 429]


def test_short_key_is_refused(database):
    with pytest.raises(RuntimeError):
        create_app(database=database, api_key="short")


def test_broken_file_stops_the_import(tmp_path):
    data, catalog, derived = fixture(tmp_path)
    (data / "blog" / "hello.json").write_text("{not json")
    with pytest.raises(InvalidContent):
        build_collections(data, catalog, derived, warnings=[])


def test_export_then_import_is_lossless(database, tmp_path):
    _, catalog, derived = fixture(tmp_path / "unused")
    export(database, tmp_path / "out")
    again = build_collections(tmp_path / "out", catalog, derived, warnings=[])
    for name in ("universities", "offerings", "blog_posts", "language_centres"):
        assert digest(again[name]) == digest(list(database[name].find())), name
