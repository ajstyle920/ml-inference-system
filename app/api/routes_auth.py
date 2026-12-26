import secrets

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.core.config import settings
from app.core.security import create_access_token

router = APIRouter()


class AuthInput(BaseModel):
    # Only fills in the form on the docs page. The real values come from settings.
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"username": "demo", "password": "demo-password"}
        }
    )

    username: str
    password: str


def is_same(given: str, expected: str) -> bool:
    # compare_digest takes the same time wherever the texts differ,
    # so response time does not hint at the correct value.
    return secrets.compare_digest(given.encode(), expected.encode())


@router.post("/login")
def login(auth: AuthInput):
    # One demo user, set through environment variables.
    # A real system would store many users with hashed passwords in a database.
    username_ok = is_same(auth.username, settings.ADMIN_USERNAME)
    password_ok = is_same(auth.password, settings.ADMIN_PASSWORD)
    if not (username_ok and password_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    access_token = create_access_token(data={"sub": auth.username})
    return {"access_token": access_token, "token_type": "bearer"}
