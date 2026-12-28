import os
import secrets
import time
from hashlib import sha256
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import Token, User, session

hasher = PasswordHasher()


class Credentials(BaseModel):
    name: str = Field(pattern=r"^[\w.-]{3,50}$")
    password: str = Field(min_length=10, max_length=128)


def digest(v: str) -> str:
    return sha256(v.encode()).hexdigest()


def save(s):
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        raise HTTPException(409, "Already exists")


def issue(s, user, response):
    access, refresh = secrets.token_urlsafe(), secrets.token_urlsafe()
    s.add(
        Token(
            id=digest(access),
            refresh=digest(refresh),
            owner=user.id,
            expires=int(time.time()) + 900,
        )
    )
    save(s)
    for name, value, age in [("access", access, 900), ("refresh", refresh, 604800)]:
        response.set_cookie(
            name,
            value,
            max_age=age,
            httponly=True,
            samesite="strict",
            secure=os.getenv("HTTPS") == "1",
            path="/api",
        )
    return {"name": user.name}


def authenticate(c, s, response, register):
    u = s.query(User).filter_by(name=c.name.lower()).first()
    if register:
        if u:
            raise HTTPException(409, "Choose another username")
        u = User(name=c.name.lower(), password=hasher.hash(c.password))
        s.add(u)
        save(s)
    else:
        try:
            if not u or not hasher.verify(u.password, c.password):
                raise HTTPException(401, "Check credentials")
        except VerifyMismatchError:
            raise HTTPException(401, "Check credentials")
    return issue(s, u, response)


def current(request: Request, s: Annotated[Session, Depends(session)]):
    t = s.get(Token, digest(request.cookies.get("access", "")))
    if not t or t.expires <= time.time():
        raise HTTPException(401, "Sign in again")
    return s.get(User, t.owner)


def rotate(request, s, response, logout=False):
    t = (
        s.query(Token)
        .filter_by(refresh=digest(request.cookies.get("refresh", "")))
        .first()
    )
    if not t or not s.query(Token).filter_by(id=t.id).delete():
        raise HTTPException(401, "Session ended")
    if logout or t.expires + 604800 - 900 <= time.time():
        save(s)
        for k in ["access", "refresh"]:
            response.delete_cookie(k, path="/api")
        if not logout:
            raise HTTPException(401, "Session ended")
        return {}
    return issue(s, s.get(User, t.owner), response)
