import os
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import SessionUser, resolve_session_user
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


CurrentSessionUser = Annotated[SessionUser, Depends(resolve_session_user)]


@app.get("/balance")
def get_balance(current_user: CurrentSessionUser) -> dict[str, int | str]:
    return {"detail": "Balance endpoint not implemented", "user_id": current_user["user_id"]}


@app.post("/deposit")
def post_deposit(current_user: CurrentSessionUser) -> dict[str, int | str]:
    return {"detail": "Deposit endpoint not implemented", "user_id": current_user["user_id"]}


@app.post("/withdraw")
def post_withdraw(current_user: CurrentSessionUser) -> dict[str, int | str]:
    return {"detail": "Withdraw endpoint not implemented", "user_id": current_user["user_id"]}


@app.post("/transfer")
def post_transfer(current_user: CurrentSessionUser) -> dict[str, int | str]:
    return {"detail": "Transfer endpoint not implemented", "user_id": current_user["user_id"]}


@app.get("/transactions")
def get_transactions(current_user: CurrentSessionUser) -> dict[str, int | str]:
    return {
        "detail": "Transactions endpoint not implemented",
        "user_id": current_user["user_id"],
    }
