import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import (
    authenticate_user,
    create_session_token,
    register_user,
    validate_credentials,
)
from app.db.migrate import apply_migrations
from app.schemas import AuthCredentialsRequest, AuthTokenResponse, RegisterResponse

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


@app.post("/register", response_model=RegisterResponse, status_code=201)
def register(payload: AuthCredentialsRequest) -> RegisterResponse:
    username, password = validate_credentials(payload.username, payload.password)
    user = register_user(username=username, password=password)
    token = create_session_token(user_id=user.id, username=user.username)

    return RegisterResponse(
        user_id=user.id,
        username=user.username,
        balance_minor=0,
        access_token=token,
    )


@app.post("/login", response_model=AuthTokenResponse)
def login(payload: AuthCredentialsRequest) -> AuthTokenResponse:
    username, password = validate_credentials(payload.username, payload.password)
    user = authenticate_user(username=username, password=password)
    token = create_session_token(user_id=user.id, username=user.username)

    return AuthTokenResponse(access_token=token)
