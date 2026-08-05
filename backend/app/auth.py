import base64
import hashlib
import hmac
import json
import os
import time
from typing import Annotated, TypedDict

from fastapi import Header, HTTPException, status


AUTH_ERROR_DETAIL = "Authentication required"
SESSION_SECRET_ENV = "SESSION_SECRET"
DEFAULT_SESSION_SECRET = "dummy-banking-dev-secret"
SESSION_TTL_SECONDS_ENV = "SESSION_TTL_SECONDS"
DEFAULT_SESSION_TTL_SECONDS = 60 * 60 * 24


class SessionUser(TypedDict):
    user_id: int


def _get_session_secret() -> bytes:
    return os.getenv(SESSION_SECRET_ENV, DEFAULT_SESSION_SECRET).encode("utf-8")


def _sign_payload(payload: bytes) -> bytes:
    return hmac.new(_get_session_secret(), payload, hashlib.sha256).digest()


def _to_base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("utf-8").rstrip("=")


def _from_base64url(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def _auth_error() -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=AUTH_ERROR_DETAIL)


def create_session_token(
    user_id: int,
    expires_in_seconds: int | None = None,
    now_timestamp: int | None = None,
) -> str:
    now = int(time.time()) if now_timestamp is None else now_timestamp
    ttl = (
        int(os.getenv(SESSION_TTL_SECONDS_ENV, str(DEFAULT_SESSION_TTL_SECONDS)))
        if expires_in_seconds is None
        else expires_in_seconds
    )

    payload = {"sub": user_id, "exp": now + ttl}
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    signature = _sign_payload(payload_bytes)
    return f"{_to_base64url(payload_bytes)}.{_to_base64url(signature)}"


def decode_session_token(token: str) -> SessionUser:
    try:
        payload_b64, signature_b64 = token.split(".", 1)
        payload_bytes = _from_base64url(payload_b64)
        signature = _from_base64url(signature_b64)
    except (ValueError, json.JSONDecodeError, base64.binascii.Error):
        raise _auth_error()

    expected_signature = _sign_payload(payload_bytes)
    if not hmac.compare_digest(signature, expected_signature):
        raise _auth_error()

    try:
        payload = json.loads(payload_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise _auth_error()

    user_id = payload.get("sub")
    expires_at = payload.get("exp")
    if not isinstance(user_id, int) or not isinstance(expires_at, int):
        raise _auth_error()

    if int(time.time()) >= expires_at:
        raise _auth_error()

    return {"user_id": user_id}


def resolve_session_user(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> SessionUser:
    if authorization is None:
        raise _auth_error()

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise _auth_error()

    return decode_session_token(token)
