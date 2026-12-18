"""JWT 密钥安全：不再使用公开硬编码默认密钥，伪造 token 无法通过校验。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt as pyjwt
import pytest

from app.core.config import settings
from app.core.security import decode_access_token

PUBLIC_DEV_SECRET = "dev-only-change-me-0123456789abcdef-32bytes"


def test_resolved_secret_never_public_default():
    secret = settings.resolved_jwt_secret
    assert secret
    assert secret != PUBLIC_DEV_SECRET
    # 进程内稳定：重复访问返回同一密钥，签发的 token 重启前可正常校验
    assert settings.resolved_jwt_secret == secret


def test_forged_token_with_public_secret_rejected():
    now = datetime.now(timezone.utc)
    forged = pyjwt.encode(
        {
            "sub": "u-admin",
            "role": "admin",
            "exp": now + timedelta(hours=1),
            "iat": now,
        },
        PUBLIC_DEV_SECRET,
        algorithm="HS256",
    )
    with pytest.raises(pyjwt.PyJWTError):
        decode_access_token(forged)


def test_token_roundtrip_with_resolved_secret():
    from app.core.security import create_access_token

    token, _expires = create_access_token("u-admin", "admin")
    payload = decode_access_token(token)
    assert payload["sub"] == "u-admin"
    assert payload["role"] == "admin"
