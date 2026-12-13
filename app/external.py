"""外部依赖客户端：会员数据模块、CRM 活动、课程、商机。

- 默认走同进程 /_stub/* 桩（httpx ASGITransport），不产生真实网络请求；
- 设置 EXTERNAL_API_BASE_URL 后，同一套代码指向真实系统（对接点见 README）；
- 相关推荐的每个外部接口独立 800ms 超时，超时该块返回空数组，不影响主体。
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any

import httpx

from app.config import Settings, load_settings

RELATED_SOURCES: tuple[tuple[str, str], ...] = (
    ("activity", "/_stub/crm/activities"),
    ("course", "/_stub/courses"),
    ("deal", "/_stub/deals"),
)

# 只保留仍处于公开或报名中的活动、课程，以及公开商机
ALLOWED_STATUS: dict[str, set[str]] = {
    "activity": {"public", "enrolling"},
    "course": {"public", "enrolling"},
    "deal": {"public"},
}

MEMBER_COMPANY_PATH = "/_stub/member/companies/{company_id}"


@asynccontextmanager
async def external_client(app: Any, settings: Settings | None = None):
    settings = settings or load_settings()
    if settings.external_api_base_url:
        client = httpx.AsyncClient(base_url=settings.external_api_base_url, timeout=None)
    else:
        client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://stub.local",
            timeout=None,
        )
    try:
        yield client
    finally:
        await client.aclose()


async def _fetch_related_one(client: httpx.AsyncClient, kind: str, path: str,
                             timeout_s: float, stats: dict[str, int]) -> list[dict[str, Any]]:
    stats["stub_calls"] += 1
    try:
        resp = await asyncio.wait_for(client.get(path), timeout=timeout_s)
    except (asyncio.TimeoutError, httpx.HTTPError):
        # wait_for 超时会取消内部任务：记录取消数，该块返回空数组
        stats["timeouts"] += 1
        stats["cancelled"] += 1
        return []
    if resp.status_code >= 400:
        return []
    try:
        payload = resp.json()
    except ValueError:
        return []
    allowed = ALLOWED_STATUS.get(kind, set())
    items: list[dict[str, Any]] = []
    for raw in payload.get("items", []):
        status = (raw.get("status") or "").lower()
        if status not in allowed:
            continue  # 不可用的直接丢弃
        item = dict(raw)
        item["type"] = kind
        items.append(item)
    return items


async def fetch_related(app: Any, settings: Settings | None = None
                        ) -> tuple[list[dict[str, Any]], dict[str, int]]:
    settings = settings or load_settings()
    timeout_s = settings.related_timeout_ms / 1000.0
    stats = {"stub_calls": 0, "timeouts": 0, "cancelled": 0}
    async with external_client(app, settings) as client:
        blocks = await asyncio.gather(
            *[_fetch_related_one(client, kind, path, timeout_s, stats)
              for kind, path in RELATED_SOURCES]
        )
    items = [item for block in blocks for item in block]
    return items[: settings.related_limit], stats


async def fetch_company(app: Any, company_id: str,
                        settings: Settings | None = None) -> dict[str, Any] | None:
    """会员数据模块接口桩读取企业档案；失败或超时不阻塞主体，company 置空。"""
    settings = settings or load_settings()
    path = MEMBER_COMPANY_PATH.format(company_id=company_id)
    try:
        async with external_client(app, settings) as client:
            resp = await asyncio.wait_for(
                client.get(path), timeout=settings.member_timeout_ms / 1000.0
            )
    except (asyncio.TimeoutError, httpx.HTTPError):
        return None
    if resp.status_code >= 400:
        return None
    try:
        return resp.json()
    except ValueError:
        return None
