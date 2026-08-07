import os
import base64
import hashlib
import hmac
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict

from app.db.config import get_database_path
from app.db.connection import connect_sqlite
from app.db.migrate import apply_migrations

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

app_name = os.getenv("APP_NAME", "Dummy Banking API")
frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
auth_token_secret = os.getenv("AUTH_TOKEN_SECRET", "dummy-banking-dev-secret")

app = FastAPI(title=app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    apply_migrations()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class DepositRequest(BaseModel):
    amount: Any

    model_config = ConfigDict(extra="forbid")


class DepositResponse(BaseModel):
    balance: float


class TransactionHistoryItem(BaseModel):
    action_type: str
    amount: float
    timestamp: str


class TransactionsResponse(BaseModel):
    transactions: list[TransactionHistoryItem]


class AuthRequest(BaseModel):
    username: Any
    password: Any

    model_config = ConfigDict(extra="forbid")


class AuthResponse(BaseModel):
    token: str


def _amount_minor_to_float(amount_minor: int) -> float:
    return float(Decimal(amount_minor) / Decimal("100"))


def _parse_amount_to_minor(amount: Any) -> int:
    if amount is None:
        raise HTTPException(status_code=422, detail="Amount is required.")

    if isinstance(amount, str):
        amount = amount.strip()
        if amount == "":
            raise HTTPException(status_code=422, detail="Amount is required.")

    if isinstance(amount, bool):
        raise HTTPException(status_code=422, detail="Amount must be a numeric value.")

    try:
        amount_decimal = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise HTTPException(
            status_code=422,
            detail="Amount must be a numeric value.",
        )

    if not amount_decimal.is_finite():
        raise HTTPException(status_code=422, detail="Amount must be a numeric value.")

    if amount_decimal <= Decimal("0"):
        raise HTTPException(status_code=422, detail="Amount must be greater than zero.")

    if amount_decimal.as_tuple().exponent < -2:
        raise HTTPException(
            status_code=422,
            detail="Amount must have at most 2 decimal places.",
        )

    return int(amount_decimal * 100)


def _validate_credentials(payload: AuthRequest) -> tuple[str, str]:
    username_raw = payload.username
    password_raw = payload.password

    if not isinstance(username_raw, str) or username_raw.strip() == "":
        raise HTTPException(status_code=422, detail="Username is required.")

    if not isinstance(password_raw, str) or password_raw == "":
        raise HTTPException(status_code=422, detail="Password is required.")

    return username_raw.strip(), password_raw


def _hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored_password_hash: str) -> bool:
    try:
        salt_hex, digest_hex = stored_password_hash.split("$", maxsplit=1)
        salt = bytes.fromhex(salt_hex)
        expected_digest = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False

    candidate_digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 100_000
    )
    return hmac.compare_digest(candidate_digest, expected_digest)


def _sign_token_payload(payload: str) -> str:
    return hmac.new(
        auth_token_secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _issue_auth_token(user_id: int) -> str:
    issued_at = int(time.time())
    payload = f"{user_id}:{issued_at}"
    signature = _sign_token_payload(payload)
    raw_token = f"{payload}:{signature}".encode("utf-8")
    return base64.urlsafe_b64encode(raw_token).decode("utf-8").rstrip("=")


def _decode_and_validate_auth_token(token: str) -> int:
    if token.strip() == "":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )

    padding = "=" * (-len(token) % 4)
    try:
        decoded = base64.urlsafe_b64decode(f"{token}{padding}").decode("utf-8")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )

    parts = decoded.split(":")
    if len(parts) != 3:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )

    user_id_part, issued_at_part, provided_signature = parts
    if issued_at_part.strip() == "":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )

    payload = f"{user_id_part}:{issued_at_part}"
    expected_signature = _sign_token_payload(payload)
    if not hmac.compare_digest(provided_signature, expected_signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )

    try:
        user_id = int(user_id_part)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )

    if user_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )

    return user_id


def get_authenticated_user_id(
    authorization: str | None = Header(default=None, alias="Authorization"),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> int:
    if authorization is not None and authorization.strip() != "":
        prefix = "Bearer "
        if not authorization.startswith(prefix):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization scheme.",
            )

        token = authorization[len(prefix) :].strip()
        return _decode_and_validate_auth_token(token)

    if x_user_id is None or x_user_id.strip() == "":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    try:
        user_id = int(x_user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authenticated user.",
        )

    if user_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authenticated user.",
        )

    return user_id


@app.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: AuthRequest) -> AuthResponse:
    username, password = _validate_credentials(payload)
    password_hash = _hash_password(password)

    connection = connect_sqlite(get_database_path())
    try:
        connection.execute("BEGIN IMMEDIATE;")
        existing = connection.execute(
            "SELECT id FROM users WHERE username = ?;",
            (username,),
        ).fetchone()
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already registered.",
            )

        user_id = connection.execute(
            "INSERT INTO users(username, password_hash) VALUES (?, ?);",
            (username, password_hash),
        ).lastrowid
        connection.execute(
            "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
            (user_id, 0),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return AuthResponse(token=_issue_auth_token(user_id))


@app.post("/login", response_model=AuthResponse)
def login(payload: AuthRequest) -> AuthResponse:
    username, password = _validate_credentials(payload)

    connection = connect_sqlite(get_database_path())
    try:
        user = connection.execute(
            "SELECT id, password_hash FROM users WHERE username = ?;",
            (username,),
        ).fetchone()
    finally:
        connection.close()

    if user is None or not _verify_password(password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    return AuthResponse(token=_issue_auth_token(user["id"]))


@app.post("/deposit", response_model=DepositResponse)
def deposit(
    payload: DepositRequest,
    user_id: int = Depends(get_authenticated_user_id),
) -> DepositResponse:
    amount_minor = _parse_amount_to_minor(payload.amount)

    connection = connect_sqlite(get_database_path())
    try:
        connection.execute("BEGIN IMMEDIATE;")

        account = connection.execute(
            "SELECT id FROM accounts WHERE user_id = ?;",
            (user_id,),
        ).fetchone()
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found.")

        account_id = account["id"]
        connection.execute(
            """
            UPDATE accounts
            SET balance_minor = balance_minor + ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (amount_minor, account_id),
        )
        connection.execute(
            "INSERT INTO transactions(account_id, action_type, amount_minor) VALUES (?, ?, ?);",
            (account_id, "deposit", amount_minor),
        )

        updated_balance_minor = connection.execute(
            "SELECT balance_minor FROM accounts WHERE id = ?;",
            (account_id,),
        ).fetchone()["balance_minor"]

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return DepositResponse(balance=_amount_minor_to_float(updated_balance_minor))


@app.get("/transactions", response_model=TransactionsResponse)
def get_transactions(
    user_id: int = Depends(get_authenticated_user_id),
) -> TransactionsResponse:
    connection = connect_sqlite(get_database_path())
    try:
        account = connection.execute(
            "SELECT id FROM accounts WHERE user_id = ?;",
            (user_id,),
        ).fetchone()
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found.")

        rows = connection.execute(
            """
            SELECT action_type, amount_minor, created_at
            FROM transactions
            WHERE account_id = ?
            ORDER BY created_at DESC, id DESC;
            """,
            (account["id"],),
        ).fetchall()
    finally:
        connection.close()

    transactions = [
        TransactionHistoryItem(
            action_type=row["action_type"],
            amount=_amount_minor_to_float(row["amount_minor"]),
            timestamp=row["created_at"],
        )
        for row in rows
    ]
    return TransactionsResponse(transactions=transactions)
