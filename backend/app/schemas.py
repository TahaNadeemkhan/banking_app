from pydantic import BaseModel


class AuthCredentialsRequest(BaseModel):
    username: str
    password: str


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RegisterResponse(BaseModel):
    user_id: int
    username: str
    balance_minor: int
    access_token: str
    token_type: str = "bearer"
