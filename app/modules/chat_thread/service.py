from uuid import UUID

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession
from app.agents.schemas import ClauseSource
from app.modules.chat_thread.models import ChatThread
from app.modules.chat_thread.repository import ChatThreadRepository
from app.modules.chat_thread.exceptions import ChatThreadNotFoundError
from app.modules.chat_thread.schemas import ChatHistoryResponse,ChatMessageResponse


class ChatThreadService:

    def __init__(self, session: AsyncSession,agent: CompiledStateGraph):
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent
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
            await self.agent.checkpointer.adelete_thread(str(thread_id))
            await self.repository.delete(thread)



    async def get_chat_history(
            self,
            user_id: int,
            thread_id: UUID
    ):
        chat_thread = await self.repository.required_owner(user_id, thread_id)
        if not chat_thread:
            raise ChatThreadNotFoundError
        config = {"configurable": {"thread_id": str(thread_id)}}
        snapshot = await self.agent.aget_state(config)
        additional_info = snapshot.values.get("additional_info", {})
        messages = []
        legacy_sources: dict[str, ClauseSource] = {}
        for message in snapshot.values.get("messages", []):
            if isinstance(message, HumanMessage):
                legacy_sources.clear()
                role, info = "user", None
            elif isinstance(message, AIMessage):
                role = "assistant"
                info = additional_info.get(message.id)
                if info is None and legacy_sources:
                    cited = {
                        key: source for key, source in legacy_sources.items() if f"[{key}]" in message.text
                    }
                    if cited:
                        info = {"clause_sources": cited}
            else:
                # 兼容旧版已经保存在检查点里的引用。
                if isinstance(message, ToolMessage) and message.name == "query_product_clause":
                    if isinstance(message.artifact, dict):
                        legacy_sources.update(message.artifact.get("clause_sources", {}))
                continue
            if message.text:
                messages.append(
                    ChatMessageResponse(role=role, content=message.text, additional_info=info)
                )
        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=messages,
            interrupt=snapshot.interrupts[0].value if snapshot.interrupts else None,
        )


