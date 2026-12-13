"""测试默认 SQLite（内存），DATABASE_URL 指向 PostgreSQL 时同一套代码可跑。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ["RELATED_STUB_DELAY_MS"] = "0"
os.environ["MEMBER_STUB_DELAY_MS"] = "0"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import stubs  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.main import app  # noqa: E402
from scripts.seed import seed  # noqa: E402

DETAIL_URL = "/api/mini/podcast/episodes/{slug}"


@pytest.fixture(scope="session", autouse=True)
def _database():
    init_db()
    seed()
    yield


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("RELATED_STUB_DELAY_MS", "0")
    monkeypatch.setenv("MEMBER_STUB_DELAY_MS", "0")
    stubs.reset_stats()
    with TestClient(app) as c:
        yield c
    stubs.reset_stats()
