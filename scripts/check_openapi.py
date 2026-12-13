"""校验 OpenAPI 响应模型与合同字段一致。

checked          = 合同点名的 8 个响应字段数
required_missing = 这 8 个字段里没出现在 EpisodeDetail.properties 的数量
extra_fields     = EpisodeDetail.properties 中不属于合同字段的数量
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import contract  # noqa: E402
from app.main import app  # noqa: E402

CONTRACT_FIELDS = (
    "title", "summary", "chapters", "guests",
    "related_items", "disclosure", "play", "external_links",
)


def main() -> int:
    spec = app.openapi()
    model = spec["components"]["schemas"]["EpisodeDetail"]
    props = set(model["properties"])
    required_missing = [f for f in CONTRACT_FIELDS if f not in props]
    extra_fields = sorted(props - set(contract.EPISODE_FIELDS))
    print(
        f"extra_fields={len(extra_fields)} "
        f"required_missing={len(required_missing)} "
        f"checked={len(CONTRACT_FIELDS)}"
    )
    if extra_fields:
        print("extra:", extra_fields)
    if required_missing:
        print("missing:", required_missing)
    return 0 if not extra_fields and not required_missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
