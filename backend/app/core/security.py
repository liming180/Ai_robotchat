"""JWT authentication for Python user-owned resources.

The Java backend and this service must receive the same ``JWT_SECRET``.
No Java configuration file is read here: configuration comes only from
Pydantic settings/environment, which also makes startup checks testable.
"""
from __future__ import annotations

import hashlib
import logging
from typing import Optional

import jwt
from fastapi import Header, HTTPException

from app.config import settings

logger = logging.getLogger(__name__)

_INSECURE_SECRETS = {"", "change-me-in-production", "changeme", "your-secret"}
_DEBUG_SECRET = "local-debug-only-jwt-secret-not-for-production"


def _fingerprint(secret: str) -> str:
    """Return a short non-reversible identifier; never log the secret itself."""
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()[:8]


def verify_secret_alignment() -> str:
    """Fail closed in production and return a safe key fingerprint.

    Protected HTTP resources still require JWT even in debug mode; the debug
    legacy identity exception is restricted to chat.
    """
    secret = (settings.jwt_secret_key or "").strip()
    if secret.lower() in _INSECURE_SECRETS:
        if not settings.app_debug:
            raise RuntimeError(
                "[鉴权] 生产模式必须配置有效 JWT_SECRET（与 Java 同源，HS512）。"
            )
        logger.warning("[鉴权] APP_DEBUG=true：未配置 JWT_SECRET，仅启用本地调试密钥")
    if settings.app_debug:
        logger.warning(
            "[鉴权] 调试模式：仅聊天允许 legacy userId 回退；memory/mood/activities/suggestions 仍强制 JWT"
        )
    fingerprint = _fingerprint(secret or _DEBUG_SECRET)
    logger.info("[鉴权] JWT 密钥指纹: %s", fingerprint)
    return fingerprint


def _configured_secret() -> str:
    secret = (settings.jwt_secret_key or "").strip()
    if secret.lower() not in _INSECURE_SECRETS:
        return secret
    if settings.app_debug:
        return _DEBUG_SECRET
    # Fail closed even if a request somehow arrives before startup validation.
    raise HTTPException(status_code=503, detail="JWT 鉴权未正确配置")


def _decode_user(authorization: Optional[str]) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="缺少 Authorization: Bearer 令牌")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="缺少 Bearer 令牌")
    try:
        payload = jwt.decode(
            token,
            _configured_secret(),
            algorithms=["HS512"],
            options={"require": ["exp", "userId"]},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="令牌已过期")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="令牌无效或缺少 userId/exp")
    user_id = payload.get("userId")
    if not isinstance(user_id, (str, int)) or not str(user_id).strip():
        raise HTTPException(status_code=401, detail="令牌缺少有效 userId")
    return str(user_id).strip()


def verify_jwt(authorization: Optional[str] = Header(None)) -> str:
    """Mandatory identity for every user-owned HTTP resource."""
    return _decode_user(authorization)


def optional_chat_user(
    authorization: Optional[str] = Header(None),
    legacy_user_id: Optional[str] = Header(None, alias="X-Legacy-User-Id"),
) -> Optional[str]:
    """Resolve optional chat identity without weakening resource endpoints.

    Normal clients use JWT. ``X-Legacy-User-Id`` is a compatibility bridge for
    trusted debug-only Java calls and is never accepted in production.
    """
    if authorization and authorization.strip():
        return _decode_user(authorization)
    if legacy_user_id and legacy_user_id.strip() and settings.app_debug:
        logger.warning("[鉴权] 聊天使用 APP_DEBUG 限定的 legacy userId 回退")
        return legacy_user_id.strip()
    return None


def legacy_chat_user_id(claimed_user_id: Optional[str]) -> Optional[str]:
    """Allow a body's legacy userId only for debug chat, never for CRUD."""
    if not settings.app_debug or not claimed_user_id or not claimed_user_id.strip():
        return None
    logger.warning("[鉴权] 聊天使用 body 中 APP_DEBUG 限定的 legacy userId 回退")
    return claimed_user_id.strip()
