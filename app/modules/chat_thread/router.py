from uuid import UUID
from fastapi import APIRouter, Depends, Header, Response,status
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.chat_thread.schemas import ChatThreadCreate,ChatThreadResponse
from app.infra.database import get_session
from app.modules.chat_thread.service import ChatThreadService
from typing import Annotated


router = APIRouter(prefix='/api/v1/chat-threads', tags=["会话管理相关接口"])

def get_chat_thread_service(session: AsyncSession = Depends(get_session)):
    return ChatThreadService(session)

@router.post("",response_model=ChatThreadResponse)
async def add(
        request: ChatThreadCreate,
        user_id: Annotated[int, Header(alias="x-user-id")],
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    return await service.add(user_id, request.title)


@router.get("",response_model=list[ChatThreadResponse])
async def list_by_user(
        user_id: int = Header(alias="x-user-id"),
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    return await service.list_by_user(user_id)


@router.patch("/{thread_id}",response_model=ChatThreadResponse)
async def rename(
        request: ChatThreadCreate,
        thread_id: UUID,
        user_id: int = Header(alias="x-user-id"),
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    return await service.rename(user_id,thread_id, request.title)

@router.delete("/{thread_id}")
async def delete(
        thread_id: UUID,
        user_id: int = Header(alias="x-user-id"),
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    await service.delete(thread_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
