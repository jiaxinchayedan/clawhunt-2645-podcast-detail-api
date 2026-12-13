"""数据库会话。默认 SQLite（本地开发/测试），DATABASE_URL 指向 PostgreSQL 时同一套代码可用。"""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import load_settings
from app.models import Base

_settings = load_settings()
DATABASE_URL = _settings.database_url

_kwargs: dict = {}
if DATABASE_URL.startswith("sqlite"):
    _kwargs["connect_args"] = {"check_same_thread": False}
    if DATABASE_URL in ("sqlite://", "sqlite:///:memory:"):
        _kwargs["poolclass"] = StaticPool

engine = create_engine(DATABASE_URL, future=True, **_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """仅用于测试/本地快速启动；正式环境走 Alembic 迁移。"""
    Base.metadata.create_all(engine)
