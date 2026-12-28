import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from app.db import session, Base
from app.main import app, attempts


@pytest.fixture()
def client(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "test.db"))
    Base.metadata.create_all(engine)

    def local():
        with Session(engine, expire_on_commit=False) as s:
            yield s

    app.dependency_overrides[session] = local
    attempts.clear()
    with TestClient(app, headers={"x-hisaab": "1"}) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def test_flow(client):
    c = client
    creds = dict(name="worker", password="strong passphrase")
    assert c.post("/api/register", json=creds).is_success
    data = b"day,period,kind,ref,amount\n2026-01-01,A,work,T1,7500"

    def send():
        return c.post("/api/documents", files={"file": ("a.csv", data)})

    id = send().json()
    assert send().status_code == 409

    def state():
        return c.get("/api/workspace").json()

    assert not state()["groups"]
    f = state()["facts"][0]
    f["data"]["amount"] = "750"
    path = "/api/facts/" + str(f["id"]) + "?status=accepted"
    assert c.post(path, json=f["data"]).is_success
    assert state()["groups"][0]["gap"] == 75000
    assert c.post("/api/refresh").is_success
    assert c.post("/api/logout").is_success
    assert c.get("/api/workspace").status_code == 401
    c.post("/api/demo")
    url = f"/api/documents/{id}"
    assert c.get(url).status_code == 404 and c.delete(url).status_code == 404
    assert c.post(path, json=f["data"]).status_code == 404
    c.post("/api/login", json=creds)
    assert c.delete(url).is_success
    assert not state()["facts"]


def test_demo(client):
    assert client.post("/api/demo").is_success
    assert client.get("/api/workspace").json()["groups"][-1]["gap"] == 125000


@pytest.mark.parametrize("name", ["a.pdf", "a.png", "x.exe", "x.csv"])
def test_bad(name):
    from app.ingest import extract
    from fastapi import HTTPException

    with pytest.raises(HTTPException):
        extract(name, b"%PDF-bad")


def test_cases_reports(client):
    import pymupdf

    c = client
    c.post("/api/demo")
    obj = dict(period="June W3", currency="INR", status="pending", note="check")
    assert c.post("/api/cases", json=obj).is_success
    case = c.get("/api/workspace").json()["cases"][0]
    path = "/api/cases?id=" + str(case["id"])
    assert c.post(path, json={**obj, "status": "resolved"}).is_success
    assert "1250.00" in c.get("/api/report/csv").text
    with pymupdf.open(stream=c.get("/api/report/pdf").content, filetype="pdf") as pdf:
        assert "1250.00" in pdf[0].get_text()
    c.post("/api/demo")
    assert c.post(path, json=obj).status_code == 404


def test_expiry(client, monkeypatch):
    from app import auth

    client.post("/api/demo")
    now = auth.time.time()
    monkeypatch.setattr(auth.time, "time", lambda: now + 901)
    assert client.get("/api/workspace").status_code == 401
    assert client.post("/api/refresh").is_success
    assert client.get("/api/workspace").is_success


def test_concurrent_duplicates(client):
    from concurrent.futures import ThreadPoolExecutor
    import pymupdf

    client.post("/api/demo")
    b = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 12, 12), False)
    b.clear_with(255)
    image = b.tobytes("png")

    def send(_):
        return client.post(
            "/api/documents", files={"file": ("tiny.png", image)}
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(send, range(2))) == [200, 409]


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "workspace"),
        ("get", "report/pdf"),
        ("get", "report/csv"),
        ("get", "documents/1"),
        ("delete", "documents/1"),
    ],
)
def test_private(client, method, path):
    assert client.request(method, "/api/" + path).status_code == 401


def test_rejection(client):
    client.post("/api/demo")

    def state():
        return client.get("/api/workspace").json()

    f = state()["facts"][-1]
    client.post("/api/facts/" + str(f["id"]) + "?status=rejected", json=f["data"])
    assert state()["groups"][-1]["gap"] == 125000
    assert state()["facts"][-1]["status"] == "rejected"


@pytest.mark.parametrize(
    "headers",
    [
        {"x-hisaab": "0"},
        {"sec-fetch-site": "cross-site"},
        {"sec-fetch-site": "same-site"},
        {"origin": "null"},
        {"origin": "https://other.invalid"},
    ],
)
def test_write_boundary(client, headers):
    response = client.post("/api/logout", headers=headers)
    assert response.status_code == 403
    assert response.headers["cache-control"] == "no-store"


def test_private_validation(client):
    r = client.post("/api/register", json={"name": "worker", "password": "short123"})
    assert r.status_code == 422
    assert "short123" not in r.text


def test_throttle(client):
    for _ in range(20):
        assert client.post("/api/login", json={}).status_code == 422
    assert client.post("/api/login", json={}).status_code == 429


def test_rotation_revocation(client):
    assert client.post("/api/demo").is_success
    old = client.cookies.get("refresh")
    assert client.post("/api/refresh").is_success
    assert (
        client.post("/api/refresh", headers={"cookie": "refresh=" + old}).status_code
        == 401
    )
    assert client.post("/api/logout").is_success
    assert client.get("/api/workspace").status_code == 401


def test_cookie_flags(client, monkeypatch):
    monkeypatch.setenv("HTTPS", "1")
    result = client.post("/api/demo")
    for header in result.headers.get_list("set-cookie"):
        assert all(
            k in header.lower()
            for k in ["httponly", "samesite=strict", "secure", "path=/api"]
        )


def test_body_budget(client):
    assert client.post("/api/login", content=b"x" * 65537).status_code == 413
    assert client.post("/api/documents", content=b"x" * 5300001).status_code == 413
