"""详情接口：字段、白名单、404 语义、播放形态。"""
from __future__ import annotations

from sqlalchemy import select

from app import contract
from app.models import Episode, Guest
from tests.conftest import DETAIL_URL


def _get(client, slug):
    return client.get(DETAIL_URL.format(slug=slug))


def test_published_episode_returns_basic_info(client):
    resp = _get(client, "founders-001")
    assert resp.status_code == 200
    body = resp.json()
    assert body["title"] == "第 1 期：从场地到产业连接"
    assert body["subtitle"] == "一位制造企业创始人的十年"
    assert body["column_name"] == "创始人播客"
    assert body["duration_sec"] == 3120
    assert body["published_at"].startswith("2026-11-02")
    assert body["cover_url"].endswith("founders-001.png")
    assert body["disclosure"]


def test_summary_is_rich_text_node_array(client):
    body = _get(client, "founders-001").json()
    assert isinstance(body["summary"], list) and body["summary"]
    assert body["summary"][0]["name"] == "h1"


def test_chapters_sorted_by_start_sec(client):
    body = _get(client, "founders-001").json()
    starts = [c["start_sec"] for c in body["chapters"]]
    assert starts == sorted(starts) == [0, 420, 1680]
    assert set(body["chapters"][0]) == {"start_sec", "title"}


def test_guests_and_company_card(client):
    body = _get(client, "founders-001").json()
    assert len(body["guests"]) == 2
    guest = body["guests"][0]
    assert set(guest) == {"display_name", "title", "role", "company"}
    company = guest["company"]
    assert set(company) == {"id", "short_name", "logo_url", "capability_tags", "cert_level"}
    assert company["short_name"] == "青禾智造"
    assert len(company["capability_tags"]) == 5  # 最多 5 个
    assert company["cert_level"] == "AAA"


def test_no_contact_fields_in_response(client, db_session):
    """验收 1：响应 JSON 中不出现 phone、mobile、wechat、email 字段。"""
    guest = db_session.scalar(select(Guest).where(Guest.display_name == "林远舟"))
    assert guest.contact_phone and guest.contact_wechat and guest.contact_email  # 库里确实有

    raw_text = _get(client, "founders-001").text
    for banned in ("phone", "mobile", "wechat", "email"):
        assert f'"{banned}"' not in raw_text
    body = _get(client, "founders-001").json()
    assert contract.find_banned_keys(body) == []


def test_play_self_hosted(client):
    body = _get(client, "founders-001").json()
    assert body["play"] == {
        "mode": "self_hosted",
        "path": "/api/mini/podcast/episodes/founders-001/play",
    }


def test_play_external_embed(client):
    body = _get(client, "founders-002").json()
    assert body["play"]["mode"] == "external_embed"
    assert body["play"]["platform"] == "小宇宙"
    assert body["play"]["url"].startswith("https://")


def test_external_links(client):
    body = _get(client, "founders-001").json()
    assert len(body["external_links"]) == 2
    assert set(body["external_links"][0]) == {"platform", "url"}


def test_episode_without_guests(client):
    body = _get(client, "founders-003").json()
    assert body["guests"] == []
    assert body["chapters"] == []


def test_removed_episode_returns_404_with_code(client):
    """验收 2：下架节目返回 404 且 code=EPISODE_UNAVAILABLE。"""
    resp = _get(client, "founders-005")
    assert resp.status_code == 404
    assert resp.json()["code"] == "EPISODE_UNAVAILABLE"


def test_draft_and_archived_episodes_return_404(client):
    for slug in ("founders-004", "founders-006"):
        resp = _get(client, slug)
        assert resp.status_code == 404, slug
        assert resp.json()["code"] == "EPISODE_UNAVAILABLE"


def test_unknown_slug_returns_404(client):
    resp = _get(client, "not-exists")
    assert resp.status_code == 404
    assert resp.json()["code"] == "EPISODE_UNAVAILABLE"


def test_soft_deleted_episode_returns_404(client, db_session):
    episode = db_session.scalar(select(Episode).where(Episode.slug == "founders-007"))
    episode.deleted_at = episode.created_at
    db_session.commit()
    try:
        resp = _get(client, "founders-007")
        assert resp.status_code == 404
        assert resp.json()["code"] == "EPISODE_UNAVAILABLE"
    finally:
        episode.deleted_at = None
        db_session.commit()
