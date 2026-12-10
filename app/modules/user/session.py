from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Cookie, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.infra.database import get_session

from .exceptions import LoginRequiredError
from .models import User
from .repository import UserRepository

SESSION_COOKIE = "insurance_session"
SESSION_LIFETIME = timedelta(hours=8)
SESSION_ISSUER = "insurance-mall"


def set_session_cookie(request: Request, response: Response, user_id: int) -> None:
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": str(user_id), "iss": SESSION_ISSUER, "iat": now, "exp": now + SESSION_LIFETIME},
        settings.user.secret.get_secret_value(),
        algorithm="HS256",
    )
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
    )


def get_current_user_id(
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> int:
    if token is None:
        raise LoginRequiredError()
    try:
        claims = jwt.decode(
            token,
            settings.user.secret.get_secret_value(),
            algorithms=["HS256"],
            issuer=SESSION_ISSUER,
            options={"require": ["exp", "iat", "sub"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise LoginRequiredError() from exc


CurrentUserId = Annotated[int, Depends(get_current_user_id)]


async def get_current_user(
    user_id: CurrentUserId,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User:
    async with session.begin():
        user = await UserRepository(session).find_by_id(user_id)
        if user is None or user.status != "active":
            raise LoginRequiredError()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
