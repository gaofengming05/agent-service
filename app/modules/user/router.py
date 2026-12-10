from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session

from .schemas import UserSessionResponse, LoginRequest, RegisterRequest, UserResponse
from .service import UserService
from .session import CurrentUser, SESSION_COOKIE, set_session_cookie

router = APIRouter(prefix="/api/v1/user", tags=["用户认证"])


def get_user_service(session: AsyncSession = Depends(get_session)) -> UserService:
    return UserService(session)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    service: UserService = Depends(get_user_service),
) -> UserSessionResponse:
    user = await service.register(payload)
    set_session_cookie(request, response, user.id)
    return UserSessionResponse(user=UserResponse.model_validate(user))


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: UserService = Depends(get_user_service),
) -> UserSessionResponse:
    user = await service.login(payload)
    set_session_cookie(request, response, user.id)
    return UserSessionResponse(user=UserResponse.model_validate(user))


@router.get("/session")
async def get_session_info(user: CurrentUser) -> UserSessionResponse:
    return UserSessionResponse(user=UserResponse.model_validate(user))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: Request) -> Response:
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(
        SESSION_COOKIE, httponly=True, secure=request.url.scheme == "https", samesite="lax"
    )
    return response
