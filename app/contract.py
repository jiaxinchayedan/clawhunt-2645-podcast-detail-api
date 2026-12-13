"""响应契约：序列化走白名单，联系方式字段一律不返回。"""
from __future__ import annotations

from typing import Any

# 联系方式类字段：任何层级都不得出现在响应里（测试与 check 脚本共用）
BANNED_CONTACT_KEYS = {
    "phone", "mobile", "wechat", "email",
    "contact_phone", "contact_mobile", "contact_wechat", "contact_email",
    "tel", "telephone", "qq", "wx",
}

EPISODE_FIELDS = (
    "title", "subtitle", "cover_url", "column_name", "duration_sec", "published_at",
    "summary", "chapters", "guests", "related_items", "disclosure", "play", "external_links",
)
CHAPTER_FIELDS = ("start_sec", "title")
GUEST_FIELDS = ("display_name", "title", "role", "company")
COMPANY_FIELDS = ("id", "short_name", "logo_url", "capability_tags", "cert_level")
RELATED_FIELDS = ("type", "id", "title", "subtitle", "status", "cover_url", "url")
EXTERNAL_LINK_FIELDS = ("platform", "url")

MAX_CAPABILITY_TAGS = 5
MAX_RELATED_ITEMS = 6


def _pick(raw: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    return {f: raw.get(f) for f in fields}


def serialize_chapter(raw: dict[str, Any]) -> dict[str, Any]:
    return _pick(raw, CHAPTER_FIELDS)


def serialize_company(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    """企业卡片白名单：企业 ID、简称、logo、最多 5 个能力标签、认证等级。"""
    if not raw:
        return None
    out = _pick(raw, COMPANY_FIELDS)
    tags = out.get("capability_tags") or []
    out["capability_tags"] = list(tags)[:MAX_CAPABILITY_TAGS]
    return out


def serialize_guest(raw: dict[str, Any]) -> dict[str, Any]:
    """嘉宾白名单：显示名、头衔、角色、企业卡片。phone/wechat/email 不在白名单内。"""
    out = _pick(raw, GUEST_FIELDS)
    out["company"] = serialize_company(raw.get("company"))
    return out


def serialize_related_item(raw: dict[str, Any]) -> dict[str, Any]:
    return _pick(raw, RELATED_FIELDS)


def serialize_external_link(raw: dict[str, Any]) -> dict[str, Any]:
    return _pick(raw, EXTERNAL_LINK_FIELDS)


def serialize_play(raw: dict[str, Any]) -> dict[str, Any]:
    """self_hosted → 播放链接接口路径；external_embed → 外部平台名与外链。"""
    mode = raw.get("mode")
    if mode == "external_embed":
        return {"mode": mode, "platform": raw.get("platform"), "url": raw.get("url")}
    return {"mode": mode, "path": raw.get("path")}


def serialize_episode(raw: dict[str, Any]) -> dict[str, Any]:
    out = _pick(raw, EPISODE_FIELDS)
    out["chapters"] = [serialize_chapter(c) for c in raw.get("chapters") or []]
    out["guests"] = [serialize_guest(g) for g in raw.get("guests") or []]
    out["related_items"] = [serialize_related_item(i) for i in raw.get("related_items") or []]
    out["external_links"] = [serialize_external_link(l) for l in raw.get("external_links") or []]
    out["play"] = serialize_play(raw.get("play") or {})
    out["related_items"] = out["related_items"][:MAX_RELATED_ITEMS]
    return out


def find_banned_keys(payload: Any) -> list[str]:
    """递归查找响应里出现的联系方式字段名。"""
    found: list[str] = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            if str(key).lower() in BANNED_CONTACT_KEYS:
                found.append(str(key))
            found.extend(find_banned_keys(value))
    elif isinstance(payload, list):
        for item in payload:
            found.extend(find_banned_keys(item))
    return found
