from fastapi.sse import ServerSentEvent
from langgraph.graph.state import CompiledStateGraph
from langchain.messages import HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.schemas import InsuranceAgentContext
from app.modules.chat.schemas import ChatRequest
from app.modules.chat_thread.exceptions import ChatThreadNotFoundError
from app.modules.chat_thread.repository import ChatThreadRepository


class ChatService:

    def __init__(self,session:AsyncSession,agent: CompiledStateGraph):
        self.agent = agent
        self.repository=ChatThreadRepository(session)

    async def chat_stream(self,user_id: int,request: ChatRequest):
        """实现Agent流式对话的函数"""

        # 判断当前thread_id是否属于当前用户
        chat_thread = await self.repository.required_owner(user_id,request.thread_id)
        if not chat_thread:
            raise ChatThreadNotFoundError

        _input = {"messages": [HumanMessage(request.message)]}
        config = {"configurable":{"thread_id": request.thread_id}}
        stream = await self.agent.astream_events(
            _input,
            config,
            version="v3",
            context=InsuranceAgentContext(user_id=user_id),
        )

        async for message in stream.messages:
            async for chunk in message.text:
                yield ServerSentEvent(data=chunk, event="message")
        yield ServerSentEvent(data="END", event="done")
