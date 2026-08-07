import os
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


class TransferRequest(BaseModel):
    amount: Any
    recipient_reference: Any = None

    model_config = ConfigDict(extra="forbid")


class TransferResponse(BaseModel):
    balance: float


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


def _parse_recipient_reference(recipient_reference: Any) -> str:
    if recipient_reference is None:
        raise HTTPException(status_code=422, detail="Recipient reference is required.")

    if not isinstance(recipient_reference, str):
        raise HTTPException(status_code=422, detail="Recipient reference must be a string.")

    normalized_recipient_reference = recipient_reference.strip()
    if normalized_recipient_reference == "":
        raise HTTPException(status_code=422, detail="Recipient reference is required.")

    return normalized_recipient_reference


def get_authenticated_user_id(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> int:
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


@app.post("/transfer", response_model=TransferResponse)
def transfer(
    payload: TransferRequest,
    user_id: int = Depends(get_authenticated_user_id),
) -> TransferResponse:
    recipient_reference = _parse_recipient_reference(payload.recipient_reference)
    amount_minor = _parse_amount_to_minor(payload.amount)

    connection = connect_sqlite(get_database_path())
    try:
        connection.execute("BEGIN IMMEDIATE;")

        account = connection.execute(
            "SELECT id, balance_minor FROM accounts WHERE user_id = ?;",
            (user_id,),
        ).fetchone()
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found.")

        if amount_minor > account["balance_minor"]:
            raise HTTPException(status_code=400, detail="Insufficient funds.")

        account_id = account["id"]
        connection.execute(
            """
            UPDATE accounts
            SET balance_minor = balance_minor - ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (amount_minor, account_id),
        )
        connection.execute(
            """
            INSERT INTO transactions(account_id, action_type, amount_minor, recipient_reference)
            VALUES (?, ?, ?, ?);
            """,
            (account_id, "transfer", amount_minor, recipient_reference),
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

    return TransferResponse(balance=_amount_minor_to_float(updated_balance_minor))
