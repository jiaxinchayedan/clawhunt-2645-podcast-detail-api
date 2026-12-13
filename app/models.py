"""业务表：统一含 id(UUID)、org_id、site_id、created_at、created_by、updated_at、deleted_at。"""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


class AuditMixin:
    """统一审计字段 + 软删除。"""

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    org_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    site_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )
    deleted_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class Episode(AuditMixin, Base):
    __tablename__ = "podcast_episodes"

    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str | None] = mapped_column(String(300), nullable=True)
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    column_name: Mapped[str] = mapped_column(String(120), nullable=False)
    duration_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    published_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    # draft / published / removed / archived
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft", index=True)
    summary_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    disclosure: Mapped[str | None] = mapped_column(Text, nullable=True)
    # self_hosted / external_embed
    play_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="self_hosted")
    play_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    external_platform: Mapped[str | None] = mapped_column(String(60), nullable=True)
    external_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    external_links: Mapped[list] = mapped_column(JSON, nullable=False, default=list)


class Chapter(AuditMixin, Base):
    __tablename__ = "podcast_chapters"

    episode_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("podcast_episodes.id"), nullable=False, index=True
    )
    start_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Guest(AuditMixin, Base):
    __tablename__ = "podcast_guests"

    episode_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("podcast_episodes.id"), nullable=False, index=True
    )
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    role: Mapped[str | None] = mapped_column(String(60), nullable=True)
    company_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    # 嘉宾本人的联系方式：库里存在，但序列化白名单一律不返回（用于验证过滤）
    contact_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    contact_wechat: Mapped[str | None] = mapped_column(String(60), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Company(AuditMixin, Base):
    """会员数据模块（桩）里的企业档案，含联系方式字段，用于验证白名单过滤。"""

    __tablename__ = "member_companies"

    short_name: Mapped[str] = mapped_column(String(120), nullable=False)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    capability_tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    cert_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    contact_mobile: Mapped[str | None] = mapped_column(String(40), nullable=True)
    contact_wechat: Mapped[str | None] = mapped_column(String(60), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(120), nullable=True)


class StubActivity(AuditMixin, Base):
    __tablename__ = "stub_activities"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)


class StubCourse(AuditMixin, Base):
    __tablename__ = "stub_courses"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)


class StubDeal(AuditMixin, Base):
    __tablename__ = "stub_deals"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # 金额一律以「分」存整数
    budget_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class PlayMode:
    SELF_HOSTED = "self_hosted"
    EXTERNAL_EMBED = "external_embed"


class EpisodeStatus:
    DRAFT = "draft"
    PUBLISHED = "published"
    REMOVED = "removed"
    ARCHIVED = "archived"


__all__ = [
    "Base",
    "AuditMixin",
    "Episode",
    "Chapter",
    "Guest",
    "Company",
    "StubActivity",
    "StubCourse",
    "StubDeal",
    "PlayMode",
    "EpisodeStatus",
    "new_id",
    "utcnow",
    "Boolean",
]
