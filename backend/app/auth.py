import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from dataclasses import dataclass

from fastapi import Header, HTTPException, status

from app.db.config import get_database_path
from app.db.connection import connect_sqlite


PBKDF2_ITERATIONS = 120_000


@dataclass(frozen=True)
class AuthenticatedUser:
    id: int
    username: str


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("utf-8")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * ((4 - len(value) % 4) % 4)
    return base64.urlsafe_b64decode(value + padding)


def _get_token_secret() -> bytes:
    secret = os.getenv("AUTH_TOKEN_SECRET", "dummy-banking-dev-secret")
    return secret.encode("utf-8")


def _get_token_ttl_seconds() -> int:
    configured = os.getenv("AUTH_TOKEN_TTL_SECONDS", "3600")
    try:
        ttl = int(configured)
    except ValueError as error:
        raise RuntimeError("AUTH_TOKEN_TTL_SECONDS must be an integer") from error

    if ttl <= 0:
        raise RuntimeError("AUTH_TOKEN_TTL_SECONDS must be greater than zero")

    return ttl


def validate_credentials(username: str, password: str) -> tuple[str, str]:
    normalized_username = username.strip()
    if not normalized_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is required.",
        )

    if not password.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password is required.",
        )

    return normalized_username, password


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return "pbkdf2_sha256${iterations}${salt}${digest}".format(
        iterations=PBKDF2_ITERATIONS,
        salt=_b64url_encode(salt),
        digest=_b64url_encode(digest),
    )


def verify_password(password: str, encoded_hash: str) -> bool:
    try:
        algorithm, iterations_str, salt_b64, digest_b64 = encoded_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False

        iterations = int(iterations_str)
        salt = _b64url_decode(salt_b64)
        expected_digest = _b64url_decode(digest_b64)
    except Exception:
        return False

    candidate_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(candidate_digest, expected_digest)


def create_session_token(user_id: int, username: str) -> str:
    payload = {
        "sub": user_id,
        "usr": username,
        "exp": int(time.time()) + _get_token_ttl_seconds(),
    }
    payload_segment = _b64url_encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    )
    signature = hmac.new(
        _get_token_secret(), payload_segment.encode("utf-8"), hashlib.sha256
    ).digest()
    signature_segment = _b64url_encode(signature)
    return f"{payload_segment}.{signature_segment}"


def decode_session_token(token: str) -> dict:
    parts = token.split(".")
    if len(parts) != 2:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session token.",
        )

    payload_segment, signature_segment = parts
    expected_signature = hmac.new(
        _get_token_secret(), payload_segment.encode("utf-8"), hashlib.sha256
    ).digest()

    try:
        supplied_signature = _b64url_decode(signature_segment)
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session token.",
        ) from error

    if not hmac.compare_digest(supplied_signature, expected_signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session token.",
        )

    try:
        payload = json.loads(_b64url_decode(payload_segment).decode("utf-8"))
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session token.",
        ) from error

    exp = payload.get("exp")
    if not isinstance(exp, int) or exp < int(time.time()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session token has expired.",
        )

    return payload


def register_user(username: str, password: str) -> AuthenticatedUser:
    password_hash = hash_password(password)
    connection = connect_sqlite(get_database_path())
    try:
        try:
            connection.execute("BEGIN;")
            user_id = connection.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?);",
                (username, password_hash),
            ).lastrowid
            connection.execute(
                "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
                (user_id, 0),
            )
            connection.commit()
        except sqlite3.IntegrityError as error:
            connection.rollback()
            if "users.username" in str(error) or "UNIQUE constraint failed: users.username" in str(error):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Username is already registered.",
                ) from error
            raise
    finally:
        connection.close()

    return AuthenticatedUser(id=user_id, username=username)


def authenticate_user(username: str, password: str) -> AuthenticatedUser:
    connection = connect_sqlite(get_database_path())
    try:
        row = connection.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?;",
            (username,),
        ).fetchone()
    finally:
        connection.close()

    if row is None or not verify_password(password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    return AuthenticatedUser(id=row["id"], username=row["username"])


def resolve_authenticated_user(authorization: str | None) -> AuthenticatedUser:
    if authorization is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is required.",
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization must be a Bearer token.",
        )

    payload = decode_session_token(token)
    user_id = payload.get("sub")
    username = payload.get("usr")

    if not isinstance(user_id, int) or not isinstance(username, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session token.",
        )

    connection = connect_sqlite(get_database_path())
    try:
        row = connection.execute(
            "SELECT id, username FROM users WHERE id = ?;",
            (user_id,),
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session token.",
        )

    return AuthenticatedUser(id=row["id"], username=row["username"])


def get_current_user(authorization: str | None = Header(default=None)) -> AuthenticatedUser:
    return resolve_authenticated_user(authorization)
