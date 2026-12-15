from uuid import UUID
from fastapi import APIRouter, Depends, Response,status,Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.chat_thread.schemas import ChatThreadCreate, ChatThreadResponse, ChatHistoryResponse
from app.infra.database import get_session
from app.modules.chat_thread.service import ChatThreadService
from app.modules.user.session import CurrentUser


router = APIRouter(prefix='/api/v1/chat-threads', tags=["会话管理相关接口"])

def get_chat_thread_service(
        request: Request,
        session: AsyncSession = Depends(get_session)
):
    agent = request.app.state.agent
    return ChatThreadService(session,agent)

@router.post("",response_model=ChatThreadResponse)
async def add(
        request: ChatThreadCreate,
        user: CurrentUser,
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    return await service.add(user.id, request.title)


@router.get("",response_model=list[ChatThreadResponse])
async def list_by_user(
        user: CurrentUser,
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    return await service.list_by_user(user.id)


@router.patch("/{thread_id}",response_model=ChatThreadResponse)
async def rename(
        request: ChatThreadCreate,
        thread_id: UUID,
        user: CurrentUser,
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    return await service.rename(user.id, thread_id, request.title)

@router.delete("/{thread_id}")
async def delete(
        thread_id: UUID,
        user: CurrentUser,
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    await service.delete(thread_id, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/{thread_id}/messages",response_model=ChatHistoryResponse)
async def list_messages(
        user: CurrentUser,
        thread_id: UUID,
        service: ChatThreadService = Depends(get_chat_thread_service),
):
    """查询用户指定会话"""
    return await service.get_chat_history(user.id, thread_id)
