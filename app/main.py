"""FastAPI 入口。"""
from __future__ import annotations

from typing import Any

from fastapi import Depends, FastAPI, Request
from sqlalchemy.orm import Session

from app import stubs
from app.db import get_db
from app.errors import ApiError, api_error_handler
from app.schemas import EpisodeDetail, ErrorOut
from app.service import build_episode_detail, get_available_episode

app = FastAPI(
    title="会员空间平台 · 节目详情聚合接口",
    version="0.1.0",
    description="GET /api/mini/podcast/episodes/{slug}：章节、嘉宾卡、相关推荐与播放信息。",
)
app.add_exception_handler(ApiError, api_error_handler)
app.include_router(stubs.router)


@app.get(
    "/api/mini/podcast/episodes/{slug}",
    response_model=EpisodeDetail,
    responses={404: {"model": ErrorOut, "description": "节目不可用"}},
    summary="节目详情聚合",
)
async def get_episode_detail(
    slug: str, request: Request, db: Session = Depends(get_db)
) -> dict[str, Any]:
    episode = get_available_episode(db, slug)
    return await build_episode_detail(db, episode, request.app)


@app.get("/healthz", tags=["ops"])
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
