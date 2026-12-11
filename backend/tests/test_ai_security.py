"""AI 接口安全加固：匿名限流、上游错误脱敏、禁止重定向。"""
from __future__ import annotations

import pytest

from app.ai import llm, service
from app.api import routes_ai
from app.core.config import settings


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    routes_ai._rate_hits.clear()
    yield
    routes_ai._rate_hits.clear()


class _Rule:
    def to_dict(self) -> dict:
        return {"answer": "规则回答"}


def test_ai_chat_rate_limited(client, monkeypatch):
    monkeypatch.setattr(settings, "ai_rate_limit_per_minute", 2)
    first = client.post("/api/ai/chat", json={"message": "你好"})
    second = client.post("/api/ai/chat", json={"message": "你好"})
    blocked = client.post("/api/ai/chat", json={"message": "你好"})
    assert first.status_code == 200
    assert second.status_code == 200
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "AI_RATE_LIMITED"


def test_rate_limit_disabled_when_zero(client, monkeypatch):
    monkeypatch.setattr(settings, "ai_rate_limit_per_minute", 0)
    for _ in range(5):
        assert client.post("/api/ai/chat", json={"message": "你好"}).status_code == 200


def test_llm_error_detail_not_exposed(monkeypatch):
    def boom(_db, _message):
        raise service.LLMError("上游返回 500: sk-should-not-leak")

    monkeypatch.setattr(service, "llm_chat", boom)
    out = service._llm_response(None, "为什么", _Rule())
    assert out["degraded"] is True
    assert "sk-should-not-leak" not in out["answer"]


def test_llm_redirect_handler_refuses_new_request():
    handler = llm._NoRedirectHandler()
    assert handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example") is None
