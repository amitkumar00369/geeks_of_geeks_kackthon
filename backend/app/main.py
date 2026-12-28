from datetime import datetime, timezone
from hashlib import sha256
from typing import Literal, Annotated
import time, secrets
from fastapi import FastAPI, HTTPException, UploadFile, Depends, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, defer
from sqlalchemy import text
from pydantic import BaseModel
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from .db import Doc, User, Fact, session
from .auth import current, Credentials, authenticate, issue, rotate, save, hasher
from .domain import Entry, reconcile
from .ingest import extract

app = FastAPI()
DB = Annotated[Session, Depends(session)]
Owner = Annotated[User, Depends(current)]
attempts: dict[str, list[float]] = {}


@app.middleware("http")
async def guard(req: Request, call_next):
    if req.method != "GET":
        if req.headers.get("x-hisaab") != "1":
            return JSONResponse({"detail": "Missing request header"}, 403)
        if int(req.headers.get("content-length", "0")) > 5300000:
            return JSONResponse({"detail": "5 MB limit"}, 413)
        if req.url.path in ("/api/login", "/api/register", "/api/demo"):
            ip = req.client.host if req.client else "-"
            now = time.time()
            attempts[ip] = [v for v in attempts.get(ip, []) if v > now - 60]
            if len(attempts[ip]) >= 20:
                return JSONResponse({"detail": "Retry in one minute"}, 429)
            attempts[ip].append(now)
    res = await call_next(req)
    res.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "frame-ancestors 'self'; object-src 'none'",
        }
    )
    return res


@app.get("/api/health")
def health(s: DB):
    s.execute(text("select 1 from users limit 1"))
    return {"ready": True}


@app.post("/api/register")
def register(c: Credentials, s: DB, response: Response):
    return authenticate(c, s, response, True)


@app.post("/api/login")
def login(c: Credentials, s: DB, response: Response):
    return authenticate(c, s, response, False)


@app.post("/api/refresh")
def refresh(request: Request, s: DB, response: Response):
    return rotate(request, s, response)


@app.post("/api/logout")
def logout(request: Request, s: DB, response: Response):
    return rotate(request, s, response, True)


class Profile(BaseModel):
    role: Literal["Delivery", "Freelance", "Daily wage", "Contract", "Gig"]
    language: Literal["English", "Hindi"]
    currency: Literal["INR", "USD", "EUR"]
    zone: str


@app.post("/api/profile")
def profile(p: Profile, u: Owner, s: DB):
    try:
        ZoneInfo(p.zone)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(422, "Unknown timezone")
    u.profile = p.model_dump()
    save(s)


def document(s, u, id):
    d = s.query(Doc).filter_by(owner=u.id, id=id).first()
    if not d:
        raise HTTPException(404, "Evidence unavailable")
    return d


def facts(s, u):
    return s.query(Fact).join(Doc).filter(Doc.owner == u.id)


def ledger(s, u):
    return reconcile(
        [
            dict(id=f.id, data=f.data)
            for f in facts(s, u).filter(Fact.status == "accepted")
        ]
    )


@app.get("/api/workspace")
def workspace(u: Owner, s: DB):
    docs = (
        s.query(Doc)
        .options(defer(Doc.blob))
        .filter_by(owner=u.id)
        .order_by(Doc.id.desc())
    )
    return dict(
        name=u.name,
        demo=u.name.startswith("demo:"),
        profile=u.profile,
        docs=[dict(id=d.id, name=d.name, mime=d.mime, snippet=d.snippet) for d in docs],
        facts=[
            dict(
                id=f.id,
                doc=f.doc,
                data=f.data,
                status=f.status,
                source=f.source,
                history=f.history,
            )
            for f in facts(s, u).order_by(Fact.id)
        ],
        groups=ledger(s, u),
    )


def ingest(s, u, name, b, accepted=False):
    if not b or len(b) > 5242880:
        raise HTTPException(413, "Choose a file up to 5 MB")
    h = sha256(b).hexdigest()
    if s.query(Doc.id).filter_by(owner=u.id, digest=h).first():
        raise HTTPException(409, "Already uploaded")
    mime, snippet, rows = extract(name, b)
    d = Doc(owner=u.id, name=name[:120], digest=h, mime=mime, blob=b, snippet=snippet)
    s.add(d)
    from sqlalchemy.exc import IntegrityError

    try:
        s.flush()
    except IntegrityError:
        raise HTTPException(409, "Already uploaded")
    for entry, source in rows:
        s.add(
            Fact(
                doc=d.id,
                data=entry.model_dump(mode="json"),
                source=source,
                status="accepted" if accepted else "pending",
            )
        )
    return d.id


@app.post("/api/documents")
def upload(file: UploadFile, u: Owner, s: DB):
    id = ingest(
        s,
        u,
        (file.filename or "").replace(chr(92), "/").split("/")[-1],
        file.file.read(5242881),
    )
    save(s)
    return id


@app.get("/api/documents/{id}")
def original(id: int, u: Owner, s: DB):
    d = document(s, u, id)
    return Response(
        d.blob,
        media_type=d.mime,
        headers={
            "Content-Disposition": "attachment"
            if d.mime == "application/pdf"
            else "inline"
        },
    )


@app.delete("/api/documents/{id}")
def remove(id: int, u: Owner, s: DB):
    d = document(s, u, id)
    s.query(Fact).filter_by(doc=d.id).delete()
    s.delete(d)
    save(s)


@app.post("/api/facts")
def create(e: Entry, u: Owner, s: DB, doc: int = 0):
    if not doc:
        d = Doc(
            owner=u.id,
            name=e.ref + " · manual",
            digest=secrets.token_hex(),
            mime="text/plain",
            blob=e.model_dump_json().encode(),
            snippet=e.model_dump_json(),
        )
        s.add(d)
        s.flush()
        doc = d.id
    else:
        document(s, u, doc)
    s.add(Fact(doc=doc, data=e.model_dump(mode="json"), source="Manual"))
    save(s)
    return doc


def stamp():
    return datetime.now(timezone.utc).isoformat()


@app.post("/api/facts/{id}")
def review(id: int, e: Entry, status: Literal["accepted", "rejected"], u: Owner, s: DB):
    f = facts(s, u).filter(Fact.id == id).with_for_update().first()
    if not f:
        raise HTTPException(404, "Record unavailable")
    f.history = [*f.history, dict(at=stamp(), before=f.data, status=f.status)]
    f.data = e.model_dump(mode="json")
    f.status = status
    save(s)


@app.post("/api/demo")
def demo(s: DB, response: Response):
    u = User(
        name="demo:" + secrets.token_hex(8),
        password=hasher.hash(secrets.token_hex()),
        profile=dict(
            role="Delivery", currency="INR", language="English", zone="Asia/Kolkata"
        ),
    )
    s.add(u)
    s.flush()
    head = "day,period,kind,ref,amount,units,target\n"
    for n, pay in enumerate([5400, 6600, 7150], 1):
        day = f"2026-06-{7 * n:02}"
        period = f"June W{n}"
        lines = [
            f"{day},{period},work,Route-{n},100,{[54, 66, 80][n - 1]},0",
            f"{day},{period},payment,NEFT-{n},{pay},1,0",
        ]
        if n == 3:
            lines.append(f"{day},{period},incentive,Peak,400,1,75")
        ingest(s, u, period + ".csv", (head + "\n".join(lines)).encode(), True)
    ingest(
        s,
        u,
        "Fuel adjustment.csv",
        (head + "2026-06-21,June W3,deduction,Fuel,250,1,0").encode(),
    )
    return issue(s, u, response)
