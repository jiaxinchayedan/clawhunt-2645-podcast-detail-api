"""校验详情接口响应落盘文件。

用法：python scripts/check_response.py .artifacts/resp.json
输出：banned_keys=0 related_items=4 cap=6 basic_ok=1 links_ok=1
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import contract  # noqa: E402


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else ".artifacts/resp.json")
    body = json.loads(path.read_text(encoding="utf-8"))

    banned = contract.find_banned_keys(body)
    related = body.get("related_items", [])
    basic_ok = int(
        bool(body.get("title"))
        and bool(body.get("column_name"))
        and isinstance(body.get("duration_sec"), int)
        and isinstance(body.get("summary"), list)
        and isinstance(body.get("chapters"), list)
        and isinstance(body.get("guests"), list)
        and bool(body.get("play", {}).get("mode"))
    )
    links = body.get("external_links", [])
    links_ok = int(
        isinstance(links, list)
        and all(set(link) == {"platform", "url"} for link in links)
        and (
            (body["play"]["mode"] == "self_hosted" and bool(body["play"].get("path")))
            or (body["play"]["mode"] == "external_embed" and bool(body["play"].get("url")))
        )
    )
    print(
        f"banned_keys={len(banned)} related_items={len(related)} "
        f"cap={contract.MAX_RELATED_ITEMS} basic_ok={basic_ok} links_ok={links_ok}"
    )
    if banned:
        print("banned:", banned)
    return 0 if not banned and basic_ok and links_ok and len(related) <= contract.MAX_RELATED_ITEMS else 1


if __name__ == "__main__":
    raise SystemExit(main())
