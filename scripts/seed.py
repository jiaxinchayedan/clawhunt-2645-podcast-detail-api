"""把 fixtures/podcast.json 灌进数据库（全部为虚构数据），可重复执行。

用法：python scripts/seed.py
输出：seeded episodes=7
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import delete, select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import (  # noqa: E402
    Chapter, Company, Episode, Guest, StubActivity, StubCourse, StubDeal,
)


def _audit(fx: dict, row_id: str | None = None) -> dict:
    out = {
        "org_id": fx["org_id"],
        "site_id": fx["site_id"],
        "created_by": fx["created_by"],
    }
    if row_id:
        out["id"] = row_id
    return out


def _upsert(db, model, data: dict, keys: dict) -> None:
    existing = db.scalar(select(model).filter_by(**keys))
    if existing is None:
        db.add(model(**data))
        return
    for field, value in data.items():
        if field not in keys and field != "id":
            setattr(existing, field, value)


def seed() -> dict:
    fx = json.loads((ROOT / "fixtures" / "podcast.json").read_text(encoding="utf-8"))
    init_db()
    with SessionLocal() as db:
        for c in fx["companies"]:
            _upsert(db, Company, {**_audit(fx, c["id"]), **{k: v for k, v in c.items() if k != "id"}},
                    {"id": c["id"]})
        for a in fx["activities"]:
            _upsert(db, StubActivity, {**_audit(fx, a["id"]), **{k: v for k, v in a.items() if k != "id"}},
                    {"id": a["id"]})
        for k in fx["courses"]:
            _upsert(db, StubCourse, {**_audit(fx, k["id"]), **{k2: v for k2, v in k.items() if k2 != "id"}},
                    {"id": k["id"]})
        for d in fx["deals"]:
            _upsert(db, StubDeal, {**_audit(fx, d["id"]), **{k: v for k, v in d.items() if k != "id"}},
                    {"id": d["id"]})
        db.flush()

        for e in fx["episodes"]:
            data = {k: v for k, v in e.items() if k not in ("chapters", "guests")}
            if data.get("published_at"):
                data["published_at"] = dt.datetime.fromisoformat(data["published_at"])
            _upsert(db, Episode, {**_audit(fx), **data}, {"slug": e["slug"]})
            db.flush()
            episode = db.scalar(select(Episode).filter_by(slug=e["slug"]))
            db.execute(delete(Chapter).where(Chapter.episode_id == episode.id))
            db.execute(delete(Guest).where(Guest.episode_id == episode.id))
            for i, ch in enumerate(e.get("chapters", [])):
                db.add(Chapter(**_audit(fx), episode_id=episode.id, sort_order=i, **ch))
            for i, g in enumerate(e.get("guests", [])):
                db.add(Guest(**_audit(fx), episode_id=episode.id, sort_order=i, **g))
        db.commit()
        episodes = len(db.scalars(select(Episode.id)).all())
    return {"episodes": episodes}


if __name__ == "__main__":
    result = seed()
    print(f"seeded episodes={result['episodes']}")
