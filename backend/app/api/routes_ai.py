"""AI 助手路由：/api/ai/chat（只读问答）与 /api/ai/status（模式检测）。"""
from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.errors import AppError
from app.db.session import get_db
from app.models.system import User
from app.ai import service, llm

router = APIRouter(prefix="/api/ai", tags=["ai"])

_RATE_WINDOW_SECONDS = 60
_rate_lock = threading.Lock()
_rate_hits: dict[str, deque[float]] = {}


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


def _check_rate_limit(request: Request) -> None:
    """按客户端 IP 做分钟级限流，避免匿名接口被刷爆上游额度。"""
    limit = settings.ai_rate_limit_per_minute
    if limit <= 0:
        return
    key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    with _rate_lock:
        hits = _rate_hits.get(key)
        if hits is None:
            hits = _rate_hits[key] = deque()
        while hits and now - hits[0] >= _RATE_WINDOW_SECONDS:
            hits.popleft()
        if len(hits) >= limit:
            raise AppError("AI_RATE_LIMITED", "AI 请求过于频繁，请稍后再试", 429)
        hits.append(now)


@router.get("/status")
def ai_status(_user: User = Depends(get_current_user)) -> dict:
    configured = settings.ai_configured
    return {
        "aiEnabled": settings.ai_enabled,
        "configured": configured,
        "mode": "llm" if configured else "rule",
        "model": settings.ai_model or None,
        "toolCallSupported": True,  # 适配层支持；具体模型能力在首次调用时验证
    }


@router.post("/chat")
def ai_chat(
    body: ChatIn,
    request: Request,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    _check_rate_limit(request)
    result = service.respond(db, body.message)
    return result
