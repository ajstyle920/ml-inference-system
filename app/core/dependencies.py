from fastapi import Header, HTTPException
from app.core.config import settings
from app.core.security import verify_access_token

#the example only fills in the form on the docs page, the real key comes from settings
def get_api_key(
    api_key: str = Header(..., openapi_examples={"demo": {"value": "demo-key"}})
):
    if api_key != settings.API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return api_key


def get_current_user(
    token: str = Header(..., description="The access_token from /login")
):
    payload = verify_access_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload
