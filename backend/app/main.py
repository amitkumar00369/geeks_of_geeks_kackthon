import os
import secrets
import time
from datetime import UTC, datetime
from hashlib import sha256
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session, defer

from .auth import Credentials, authenticate, current, hasher, issue, rotate, save
from .db import Case, Doc, Fact, User, session
from .domain import Entry, Ref, reconcile
from .ingest import extract
from .providers import propose, provider, redact
from .report import render

app = FastAPI()
DB = Annotated[Session, Depends(session)]
Owner = Annotated[User, Depends(current)]
attempts: dict[str, list[float]] = {}


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    # Validation details may include submitted passwords or financial data.
    return JSONResponse({"detail": "Check required fields, dates and amounts."}, 422)


def check_write(req: Request) -> JSONResponse | None:
    headers = req.headers
    scheme = "https" if os.getenv("HTTPS") == "1" else req.url.scheme
    expected = f"{scheme}://{headers.get('host', '')}"
    if (
        headers.get("x-hisaab") != "1"
        or headers.get("sec-fetch-site", "same-origin") != "same-origin"
        or headers.get("origin", expected) != expected
    ):
        return JSONResponse({"detail": "Request origin or header rejected"}, 403)
    length = headers.get("content-length", "0")
    if (
        "transfer-encoding" in headers
        or not length.isascii()
        or not length.isdecimal()
        or len(length) > 10
    ):
        return JSONResponse({"detail": "Use a fixed-length request"}, 400)
    limit = 5300000 if req.url.path == "/api/documents" else 65536
    if int(length) > limit:
        return JSONResponse({"detail": "Request too large"}, 413)
    if req.url.path in ("/api/login", "/api/register", "/api/demo"):
        ip = req.client.host if req.client else "-"
        now = time.monotonic()
        if len(attempts) >= 4096:
            for key in list(attempts):
                if not attempts[key] or attempts[key][-1] <= now - 60:
                    del attempts[key]
            if ip not in attempts and len(attempts) >= 4096:
                return JSONResponse({"detail": "Please retry later"}, 429)
        attempts[ip] = [v for v in attempts.get(ip, []) if v > now - 60]
        if len(attempts[ip]) >= 20:
            return JSONResponse(
                {"detail": "Retry in one minute"}, 429, headers={"Retry-After": "60"}
            )
        attempts[ip].append(now)
    return None


@app.middleware("http")
async def guard(req: Request, call_next):
    blocked = check_write(req) if req.method != "GET" else None
    res = blocked if blocked is not None else await call_next(req)
    res.headers.update(
        {
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Cross-Origin-Resource-Policy": "same-origin",
            "Content-Security-Policy": "frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        }
    )
    if os.getenv("HTTPS") == "1":
        res.headers["Strict-Transport-Security"] = "max-age=31536000"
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
            {"id": f.id, "data": f.data}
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
    return {
        "name": u.name,
        "demo": u.name.startswith("demo:"),
        "profile": u.profile,
        "docs": [
            {
                "id": d.id,
                "name": d.name,
                "mime": d.mime,
                "excerpt": redact(d.snippet),
                "snippet": d.snippet,
            }
            for d in docs
        ],
        "facts": [
            {
                "id": f.id,
                "doc": f.doc,
                "data": f.data,
                "status": f.status,
                "source": f.source,
                "history": f.history,
            }
            for f in facts(s, u).order_by(Fact.id)
        ],
        "groups": ledger(s, u),
        "provider": provider(),
        "cases": [
            {
                "id": c.id,
                "period": c.period,
                "currency": c.currency,
                "history": c.history,
            }
            for c in s.query(Case).filter_by(owner=u.id)
        ],
    }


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
    return datetime.now(UTC).isoformat()


@app.post("/api/facts/{id}")
def review(id: int, e: Entry, status: Literal["accepted", "rejected"], u: Owner, s: DB):
    f = facts(s, u).filter(Fact.id == id).with_for_update().first()
    if not f:
        raise HTTPException(404, "Record unavailable")
    f.history = [*f.history, {"at": stamp(), "before": f.data, "status": f.status}]
    f.data = e.model_dump(mode="json")
    f.status = status
    save(s)


@app.post("/api/demo")
def demo(s: DB, response: Response):
    u = User(
        name="demo:" + secrets.token_hex(8),
        password=hasher.hash(secrets.token_hex()),
        profile={
            "role": "Delivery",
            "currency": "INR",
            "language": "English",
            "zone": "Asia/Kolkata",
        },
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


@app.get("/api/report/{fmt}")
def export(fmt: Literal["csv", "pdf"], u: Owner, s: DB):
    sources = {f.id: f"Doc {f.doc} / {f.source}" for f in facts(s, u)}
    return Response(
        render(ledger(s, u), sources, fmt, u.name.startswith("demo:")),
        media_type="application/pdf" if fmt == "pdf" else "text/csv",
        headers={"Content-Disposition": f"attachment; filename=hisaab.{fmt}"},
    )


class Update(BaseModel):
    period: Ref
    currency: str
    status: Literal["pending", "reviewed", "resolved", "closed"]
    note: str = Field(min_length=1, max_length=500)
    doc: int = 0


@app.post("/api/cases")
def update(x: Update, u: Owner, s: DB, id: int = 0):
    if x.doc:
        document(s, u, x.doc)
    if id:
        case = s.query(Case).filter_by(id=id, owner=u.id).with_for_update().first()
        if not case:
            raise HTTPException(404, "Case unavailable")
    else:
        if not any(
            g["period"] == x.period
            and g["currency"] == x.currency
            and g["status"] != "Matched"
            for g in ledger(s, u)
        ):
            raise HTTPException(422, "Select a difference")
        case = Case(owner=u.id, period=x.period, currency=x.currency, history=[])
        s.add(case)
    case.history = [
        *case.history,
        {"at": stamp(), "note": x.note, "status": x.status, "doc": x.doc},
    ]
    save(s)


class Consent(BaseModel):
    approved: Literal[True]
    mode: Literal["groq", "ollama"]
    excerpt: str = Field(min_length=3, max_length=2400)


@app.post("/api/propose/{id}")
def suggest(id: int, x: Consent, u: Owner, s: DB):
    d = document(s, u, id)
    if (
        x.mode != provider()
        or x.excerpt not in redact(d.snippet)
        or u.name.startswith("demo:")
    ):
        raise HTTPException(422, "Check provider and excerpt")
    try:
        rows = propose(x.excerpt)
    except (KeyError, TypeError, ValueError, IndexError, httpx.HTTPError):
        raise HTTPException(503, "Extraction unavailable. Enter manually.")
    if not rows:
        raise HTTPException(422, "No supported values. Enter manually.")
    for p in rows:
        s.add(
            Fact(
                doc=id,
                source="Proposal: " + p.quote,
                data=p.entry.model_dump(mode="json"),
            )
        )
    save(s)
