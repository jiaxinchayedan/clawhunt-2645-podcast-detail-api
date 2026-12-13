"""响应模型（OpenAPI 由这些模型生成）。"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChapterOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_sec: int
    title: str


class CompanyOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    short_name: str | None = None
    logo_url: str | None = None
    capability_tags: list[str] = Field(default_factory=list)
    cert_level: str | None = None


class GuestOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str
    title: str | None = None
    role: str | None = None
    company: CompanyOut | None = None


class RelatedItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["activity", "course", "deal"]
    id: str
    title: str
    subtitle: str | None = None
    status: str
    cover_url: str | None = None
    url: str | None = None


class PlaySelfHosted(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["self_hosted"]
    path: str | None = None


class PlayExternalEmbed(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["external_embed"]
    platform: str | None = None
    url: str | None = None


class ExternalLinkOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: str
    url: str


class EpisodeDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    subtitle: str | None = None
    cover_url: str | None = None
    column_name: str
    duration_sec: int
    published_at: str | None = None
    summary: list[dict]
    chapters: list[ChapterOut]
    guests: list[GuestOut]
    related_items: list[RelatedItemOut]
    disclosure: str | None = None
    play: PlaySelfHosted | PlayExternalEmbed
    external_links: list[ExternalLinkOut]


class ErrorOut(BaseModel):
    code: str
    message: str
