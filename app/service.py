"""节目详情聚合：基本信息 + 清洗后的 summary + 章节 + 嘉宾卡 + 相关推荐 + 播放信息。"""
from __future__ import annotations

import asyncio
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import contract
from app.errors import EpisodeUnavailable
from app.external import fetch_company, fetch_related
from app.models import Chapter, Episode, EpisodeStatus, Guest, PlayMode
from app.richtext import to_rich_text


def get_available_episode(db: Session, slug: str) -> Episode:
    """未发布、已下架、已归档的节目一律 404 / EPISODE_UNAVAILABLE。"""
    episode = db.scalar(
        select(Episode).where(Episode.slug == slug, Episode.deleted_at.is_(None))
    )
    if episode is None or episode.status != EpisodeStatus.PUBLISHED:
        raise EpisodeUnavailable(slug)
    return episode


def _play_payload(episode: Episode) -> dict[str, Any]:
    if episode.play_mode == PlayMode.EXTERNAL_EMBED:
        return {
            "mode": PlayMode.EXTERNAL_EMBED,
            "platform": episode.external_platform,
            "url": episode.external_url,
        }
    return {
        "mode": PlayMode.SELF_HOSTED,
        "path": episode.play_path
        or f"/api/mini/podcast/episodes/{episode.slug}/play",
    }


async def build_episode_detail(db: Session, episode: Episode, app: Any) -> dict[str, Any]:
    chapters = db.scalars(
        select(Chapter)
        .where(Chapter.episode_id == episode.id, Chapter.deleted_at.is_(None))
        .order_by(Chapter.start_sec, Chapter.sort_order)
    ).all()
    guests = db.scalars(
        select(Guest)
        .where(Guest.episode_id == episode.id, Guest.deleted_at.is_(None))
        .order_by(Guest.sort_order)
    ).all()

    company_ids = [g.company_id for g in guests if g.company_id]
    companies: dict[str, dict[str, Any] | None] = {}
    if company_ids:
        fetched = await asyncio.gather(
            *[fetch_company(app, cid) for cid in dict.fromkeys(company_ids)]
        )
        for cid, data in zip(dict.fromkeys(company_ids), fetched):
            companies[cid] = data if data and data.get("found") else None

    related_items, _stats = await fetch_related(app)

    raw = {
        "title": episode.title,
        "subtitle": episode.subtitle,
        "cover_url": episode.cover_url,
        "column_name": episode.column_name,
        "duration_sec": episode.duration_sec,
        "published_at": episode.published_at.isoformat() if episode.published_at else None,
        "summary": to_rich_text(episode.summary_md),
        "chapters": [{"start_sec": c.start_sec, "title": c.title} for c in chapters],
        "guests": [
            {
                "display_name": g.display_name,
                "title": g.title,
                "role": g.role,
                # 嘉宾联系方式在库里存在，但白名单不返回
                "contact_phone": g.contact_phone,
                "contact_wechat": g.contact_wechat,
                "contact_email": g.contact_email,
                "company": companies.get(g.company_id) if g.company_id else None,
            }
            for g in guests
        ],
        "related_items": related_items,
        "disclosure": episode.disclosure,
        "play": _play_payload(episode),
        "external_links": episode.external_links or [],
    }
    return contract.serialize_episode(raw)
