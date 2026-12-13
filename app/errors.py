"""统一错误码。"""
from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

EPISODE_UNAVAILABLE = "EPISODE_UNAVAILABLE"


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class EpisodeUnavailable(ApiError):
    def __init__(self, slug: str) -> None:
        super().__init__(404, EPISODE_UNAVAILABLE, f"节目不可用：{slug}")


async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, content={"code": exc.code, "message": exc.message}
    )
