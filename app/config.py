"""配置只从环境变量读取；每次请求重新读取，便于测试与运行期调整。"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    related_timeout_ms: int
    member_timeout_ms: int
    external_api_base_url: str | None
    related_stub_delay_ms: int
    member_stub_delay_ms: int
    related_limit: int


def load_settings() -> Settings:
    """每次调用都重新读环境变量（RELATED_STUB_DELAY_MS 按请求生效）。"""
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./.artifacts/app.db"),
        related_timeout_ms=int(os.getenv("RELATED_TIMEOUT_MS", "800")),
        member_timeout_ms=int(os.getenv("MEMBER_TIMEOUT_MS", "800")),
        external_api_base_url=os.getenv("EXTERNAL_API_BASE_URL") or None,
        related_stub_delay_ms=int(os.getenv("RELATED_STUB_DELAY_MS", "0")),
        member_stub_delay_ms=int(os.getenv("MEMBER_STUB_DELAY_MS", "0")),
        related_limit=int(os.getenv("RELATED_LIMIT", "6")),
    )
