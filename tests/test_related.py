"""相关推荐：过滤、上限、800ms 超时降级。"""
from __future__ import annotations

import time

from app import stubs
from app.models import StubActivity
from tests.conftest import DETAIL_URL


def test_related_keeps_only_available_items(client):
    body = client.get(DETAIL_URL.format(slug="founders-001")).json()
    items = body["related_items"]
    assert len(items) == 4
    assert {i["type"] for i in items} == {"activity", "course", "deal"}
    for item in items:
        assert item["status"] in ("public", "enrolling")
    assert all(i["title"] not in ("未公开活动", "已结束活动", "已关闭课程", "已关闭商机") for i in items)


def test_related_item_shape(client):
    item = client.get(DETAIL_URL.format(slug="founders-001")).json()["related_items"][0]
    assert set(item) == {"type", "id", "title", "subtitle", "status", "cover_url", "url"}


def test_related_capped_at_six(client, db_session):
    for i in range(8):
        db_session.add(
            StubActivity(
                org_id="11111111-1111-1111-1111-111111111111",
                site_id="22222222-2222-2222-2222-222222222222",
                title=f"新增活动 {i}",
                status="public",
                url=f"/pages/activity/extra-{i}",
            )
        )
    db_session.commit()
    try:
        items = client.get(DETAIL_URL.format(slug="founders-001")).json()["related_items"]
        assert len(items) == 6
    finally:
        for row in db_session.query(StubActivity).filter(StubActivity.title.like("新增活动 %")).all():
            db_session.delete(row)
        db_session.commit()


def test_related_timeout_returns_empty_within_one_second(client, monkeypatch):
    """验收 3：相关推荐接口桩延迟 2 秒，详情接口仍在 1 秒内返回且 related_items 为空数组。"""
    monkeypatch.setenv("RELATED_STUB_DELAY_MS", "2000")
    stubs.reset_stats()
    started = time.perf_counter()
    resp = client.get(DETAIL_URL.format(slug="founders-001"))
    elapsed = time.perf_counter() - started

    assert resp.status_code == 200
    body = resp.json()
    assert body["related_items"] == []
    assert elapsed < 1.0, f"elapsed={elapsed:.3f}s"

    snapshot = stubs.stats_snapshot()
    calls = sum(snapshot.get(k, {}).get("calls", 0) for k in ("activity", "course", "deal"))
    cancelled = sum(snapshot.get(k, {}).get("cancelled", 0) for k in ("activity", "course", "deal"))
    assert calls == 3
    assert cancelled == 3
    # 主体不受影响
    assert body["title"] and body["guests"] and body["chapters"]
    print(f"elapsed_s={elapsed:.3f} stub_calls={calls} related_items={len(body['related_items'])} cancelled={cancelled}")


def test_related_non_empty_when_no_delay(client, monkeypatch):
    monkeypatch.setenv("RELATED_STUB_DELAY_MS", "0")
    body = client.get(DETAIL_URL.format(slug="founders-001")).json()
    assert len(body["related_items"]) == 4


def test_related_delay_is_read_per_request(client, monkeypatch):
    monkeypatch.setenv("RELATED_STUB_DELAY_MS", "2000")
    assert client.get(DETAIL_URL.format(slug="founders-001")).json()["related_items"] == []
    monkeypatch.setenv("RELATED_STUB_DELAY_MS", "0")
    assert len(client.get(DETAIL_URL.format(slug="founders-001")).json()["related_items"]) == 4
