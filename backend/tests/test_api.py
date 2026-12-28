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
