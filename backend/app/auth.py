from fastapi import HTTPException, Request

from app.config import settings


async def verify_token(request: Request) -> None:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={"error": {"code": "UNAUTHORIZED", "message": "Invalid or missing API token"}},
        )
    token = auth_header[7:]
    if token != settings.shelflife_api_token:
        raise HTTPException(
            status_code=401,
            detail={"error": {"code": "UNAUTHORIZED", "message": "Invalid or missing API token"}},
        )
