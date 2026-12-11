from fastapi import APIRouter
from pydantic import BaseModel
from app.core.security import create_access_token

router = APIRouter()


class AuthInput(BaseModel):
    username: str
    password: str

@router.post("/login")
def login(auth: AuthInput):
    # For demonstration purposes, we are using hardcoded credentials.
    # In a real application, you should verify the username and password against a database.
    if auth.username == "admin" and auth.password == "password":
        access_token = create_access_token(data={"sub": auth.username})
        return {"access_token": access_token, "token_type": "bearer"}
    else:
        return {"error": "Invalid username or password"}