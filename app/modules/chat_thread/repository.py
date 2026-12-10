from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from app.modules.chat_thread.models import ChatThread
from sqlalchemy import select

class ChatThreadRepository:

    def __init__(self,session: AsyncSession) -> None:
        self.session = session

    async def add(
            self,
            chat_thread: ChatThread,
    ):
        self.session.add(chat_thread)

    async def list_by_user(
            self,
            user_id: int
    ) -> list[ChatThread]:
        chat_thread = select(ChatThread).where(ChatThread.user_id == user_id).order_by(ChatThread.updated_at.desc(),ChatThread.created_at.desc())
        result = await self.session.scalars(chat_thread)
        return list(result.all())

    async def required_owner(
            self,
            user_id: int,
            thread_id: UUID,
    ) -> ChatThread | None:
        return await self.session.scalar(
            select(ChatThread).where(
                ChatThread.id == thread_id,
                ChatThread.user_id == user_id
            )
        )

    async def delete(
            self,
            thread: ChatThread
    ):
        await self.session.delete(thread)



