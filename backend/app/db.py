import os

from sqlalchemy import (
    JSON,
    Column,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session

engine = create_engine(
    os.getenv("DATABASE_URL", "sqlite:///ledger.db"), hide_parameters=True
)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    password = Column(String)
    profile = Column(JSON, default=dict)


class Token(Base):
    __tablename__ = "sessions"
    id = Column(String, primary_key=True)
    owner = Column(ForeignKey("users.id"))
    refresh = Column(String, unique=True)
    expires = Column(Integer)


class Doc(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    owner = Column(ForeignKey("users.id"), index=True)
    digest = Column(String)
    name = Column(String)
    mime = Column(String)
    blob = Column(LargeBinary)
    snippet = Column(String)
    __table_args__ = (UniqueConstraint("owner", "digest"),)


class Fact(Base):
    __tablename__ = "facts"
    id = Column(Integer, primary_key=True)
    doc = Column(ForeignKey("documents.id"), index=True)
    data = Column(JSON)
    status = Column(String, default="pending")
    history = Column(JSON, default=list)
    source = Column(String)


class Case(Base):
    __tablename__ = "cases"
    id = Column(Integer, primary_key=True)
    owner = Column(ForeignKey("users.id"))
    period = Column(String)
    currency = Column(String)
    history = Column(JSON)


def session():
    with Session(engine, expire_on_commit=False) as s:
        yield s
