"""OpenAPI 契约。"""
from __future__ import annotations

from app import contract
from app.main import app

PATH = "/api/mini/podcast/episodes/{slug}"


def _schema():
    spec = app.openapi()
    return spec["paths"][PATH]["get"]["responses"]["200"]["content"]["application/json"]["schema"]


def test_path_and_method_exist():
    spec = app.openapi()
    assert PATH in spec["paths"]
    assert "get" in spec["paths"][PATH]
    assert "404" in spec["paths"][PATH]["get"]["responses"]


def test_response_fields_match_contract():
    schema = _schema()
    assert schema["$ref"].endswith("EpisodeDetail")
    model = app.openapi()["components"]["schemas"]["EpisodeDetail"]
    props = set(model["properties"])
    assert props == set(contract.EPISODE_FIELDS)
    # 可空字段（subtitle/cover_url/published_at/disclosure）允许非必填，其余必须 required
    assert set(model["required"]) == set(contract.EPISODE_FIELDS) - {
        "subtitle", "cover_url", "published_at", "disclosure",
    }


def test_no_contact_fields_in_schema():
    spec = app.openapi()
    for model in spec["components"]["schemas"].values():
        assert contract.find_banned_keys(model.get("properties", {})) == []


def test_guest_and_company_models_are_whitelisted():
    schemas = app.openapi()["components"]["schemas"]
    assert set(schemas["GuestOut"]["properties"]) == set(contract.GUEST_FIELDS)
    assert set(schemas["CompanyOut"]["properties"]) == set(contract.COMPANY_FIELDS)
