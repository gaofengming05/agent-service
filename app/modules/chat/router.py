from fastapi import APIRouter,Depends,Request
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.sse import EventSourceResponse, ServerSentEvent
from .schemas import ChatRequest
from .service import ChatService
from ..user.session import CurrentUser
from ...infra.database import get_session

router = APIRouter(prefix="/api/v1/chat", tags=["对话接口"])

def get_chat_service(
        http_request: Request,
        session: AsyncSession = Depends(get_session)
):
    agent = http_request.app.state.agent
    return ChatService(session,agent)

@router.post("",response_class=EventSourceResponse)
async def chat(
        request: ChatRequest,
        user: CurrentUser,
        service: ChatService = Depends(get_chat_service)
):
    async for sse in service.chat_stream(user.id,request):
        yield sse

@router.get("/{thread_id}/messages")
async def get_messages()



















