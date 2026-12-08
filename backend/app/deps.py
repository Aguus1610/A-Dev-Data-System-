from __future__ import annotations

from fastapi import Depends, Header, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .config import settings
from .domain.authz import can
from .security import read_token

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {})
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def db():
    s = SessionLocal()
    try: yield s
    finally: s.close()


def current(authorization: str = Header(default="")) -> dict:
    if not settings.secret_key: raise HTTPException(503, "ASV_SECRET_KEY no configurada")
    data = read_token(settings.secret_key, authorization.removeprefix("Bearer ").strip())
    if not data: raise HTTPException(401, "no autorizado")
    return data


def need(action: str):
    """Dependencia: exige sesión válida Y permiso del rol para la acción."""
    def dep(c: dict = Depends(current)) -> dict:
        if not can(c["role"], action): raise HTTPException(403, "sin permiso")
        return c
    return dep
