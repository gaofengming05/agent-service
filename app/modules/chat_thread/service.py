from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.chat_thread.models import ChatThread
from app.modules.chat_thread.repository import ChatThreadRepository
from uuid import UUID
from sqlalchemy import update
from app.modules.chat_thread.exceptions import ChatThreadNotFoundError

class ChatThreadService:

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ChatThreadRepository(session)
    async def add(self,user_id: int,title: str) -> ChatThread:

        async with self.session.begin():
            chat_thread = ChatThread(user_id=user_id, title=title)
            await self.repository.add(chat_thread)
            return chat_thread


    async def list_by_user(self,user_id: int) -> list[ChatThread]:
        chat_threads = await self.repository.list_by_user(user_id)
        return chat_threads

    async def rename(
        self,
        user_id: int,
        thread_id: UUID,
        title: str,
    ) -> ChatThread:
        async with self.session.begin():
            chat_thread = await self.repository.required_owner(user_id, thread_id)
            if chat_thread is None:
                raise ChatThreadNotFoundError
            chat_thread.title = title
            await self.session.flush()
            await self.session.refresh(chat_thread)
            return chat_thread

    async def delete(
            self,
            thread_id: UUID,
            user_id: int
    ):
        async with self.session.begin():
            thread = await self.repository.required_owner(user_id, thread_id)
            if thread is None:
                raise ChatThreadNotFoundError
            await self.repository.delete(thread)
