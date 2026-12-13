"""同进程接口桩：会员数据模块、CRM 活动、课程、商机。

真实系统对接点见 README「对接点」。RELATED_STUB_DELAY_MS 每次请求重新读取。
"""
from __future__ import annotations

import asyncio
import os
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Company, StubActivity, StubCourse, StubDeal

router = APIRouter(prefix="/_stub", tags=["stub"])

STATS: dict[str, dict[str, int]] = {}


def reset_stats() -> None:
    STATS.clear()


def stats_snapshot() -> dict[str, dict[str, int]]:
    return {k: dict(v) for k, v in STATS.items()}


def _bump(kind: str, field: str) -> None:
    STATS.setdefault(kind, {"calls": 0, "cancelled": 0})[field] += 1


async def _apply_delay(kind: str, env_name: str) -> None:
    """每次请求都重新读环境变量。"""
    delay_ms = int(os.getenv(env_name, "0"))
    if delay_ms <= 0:
        return
    try:
        await asyncio.sleep(delay_ms / 1000.0)
    except asyncio.CancelledError:
        _bump(kind, "cancelled")
        raise


def _serialize(obj: Any, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    out = {
        "id": obj.id,
        "title": getattr(obj, "title", None),
        "subtitle": getattr(obj, "subtitle", None),
        "status": getattr(obj, "status", None),
        "cover_url": getattr(obj, "cover_url", None),
        "url": getattr(obj, "url", None),
    }
    if extra:
        out.update(extra)
    return out


@router.get("/member/companies/{company_id}")
async def stub_company(company_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    _bump("member", "calls")
    await _apply_delay("member", "MEMBER_STUB_DELAY_MS")
    company = db.get(Company, company_id)
    if company is None or company.deleted_at is not None:
        return {"id": company_id, "found": False}
    # 桩故意返回完整档案（含联系方式），由 contract 白名单过滤
    return {
        "id": company.id,
        "short_name": company.short_name,
        "logo_url": company.logo_url,
        "capability_tags": company.capability_tags or [],
        "cert_level": company.cert_level,
        "contact_phone": company.contact_phone,
        "contact_mobile": company.contact_mobile,
        "contact_wechat": company.contact_wechat,
        "contact_email": company.contact_email,
        "found": True,
    }


@router.get("/crm/activities")
async def stub_activities(db: Session = Depends(get_db)) -> dict[str, Any]:
    _bump("activity", "calls")
    await _apply_delay("activity", "RELATED_STUB_DELAY_MS")
    rows = db.scalars(
        select(StubActivity).where(StubActivity.deleted_at.is_(None)).order_by(StubActivity.created_at)
    ).all()
    return {"items": [_serialize(r) for r in rows]}


@router.get("/courses")
async def stub_courses(db: Session = Depends(get_db)) -> dict[str, Any]:
    _bump("course", "calls")
    await _apply_delay("course", "RELATED_STUB_DELAY_MS")
    rows = db.scalars(
        select(StubCourse).where(StubCourse.deleted_at.is_(None)).order_by(StubCourse.created_at)
    ).all()
    return {"items": [_serialize(r) for r in rows]}


@router.get("/deals")
async def stub_deals(db: Session = Depends(get_db)) -> dict[str, Any]:
    _bump("deal", "calls")
    await _apply_delay("deal", "RELATED_STUB_DELAY_MS")
    rows = db.scalars(
        select(StubDeal).where(StubDeal.deleted_at.is_(None)).order_by(StubDeal.created_at)
    ).all()
    return {"items": [_serialize(r, {"budget_cents": r.budget_cents}) for r in rows]}
