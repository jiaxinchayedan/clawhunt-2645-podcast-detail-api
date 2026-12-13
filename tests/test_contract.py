"""白名单序列化器单元测试。"""
from __future__ import annotations

from app import contract


def test_guest_contact_fields_are_dropped():
    raw = {
        "display_name": "某嘉宾",
        "title": "创始人",
        "role": "主讲",
        "phone": "000",
        "mobile": "000",
        "wechat": "wx",
        "email": "a@example.invalid",
        "contact_phone": "000",
        "company": None,
    }
    out = contract.serialize_guest(raw)
    assert set(out) == {"display_name", "title", "role", "company"}
    assert contract.find_banned_keys(out) == []


def test_company_whitelist_and_tag_cap():
    raw = {
        "id": "c1",
        "short_name": "某某企业",
        "logo_url": None,
        "capability_tags": ["a", "b", "c", "d", "e", "f", "g"],
        "cert_level": "AAA",
        "contact_phone": "000",
        "contact_email": "x@example.invalid",
        "found": True,
    }
    out = contract.serialize_company(raw)
    assert set(out) == {"id", "short_name", "logo_url", "capability_tags", "cert_level"}
    assert out["capability_tags"] == ["a", "b", "c", "d", "e"]
    assert contract.find_banned_keys(out) == []


def test_play_modes():
    assert contract.serialize_play({"mode": "self_hosted", "path": "/p", "url": "u"}) == {
        "mode": "self_hosted",
        "path": "/p",
    }
    assert contract.serialize_play({"mode": "external_embed", "platform": "小宇宙", "url": "u"}) == {
        "mode": "external_embed",
        "platform": "小宇宙",
        "url": "u",
    }


def test_related_cap_is_six():
    raw = {"related_items": [{"id": str(i), "title": f"t{i}", "status": "public"} for i in range(9)]}
    out = contract.serialize_episode(raw)
    assert len(out["related_items"]) == 6


def test_find_banned_keys_detects_nested():
    payload = {"guests": [{"company": {"email": "x"}}]}
    assert contract.find_banned_keys(payload) == ["email"]
