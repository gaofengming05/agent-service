import json

from fastapi.sse import ServerSentEvent
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langgraph.graph.state import CompiledStateGraph
from langgraph.stream import CustomTransformer
from langgraph.types import Command
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.schemas import AdditionalInfo, ClauseSource, InsuranceAgentContext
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

        if request.decision is not None:
            graph_input = Command(resume=request.decision.model_dump(exclude_none=True))
        else:
            graph_input = {"messages": [HumanMessage(content=request.message)]}
        config = {"configurable": {"thread_id": str(request.thread_id)}}
        sources: dict[str, ClauseSource] = {}
        async with await self.agent.astream_events(
            graph_input,
            config,
            version="v3",
            transformers=[CustomTransformer],
            context=InsuranceAgentContext(user_id=user_id),
        ) as stream:
            # 读取原始事件流，接收保险顾问子图的文本和工具自定义事件。
            async for event in stream:
                if event["method"] == "custom":
                    payload = event["params"]["data"]
                    if isinstance(payload, dict) and payload.get("type") == "additional_info":
                        info = payload["data"]
                        sources.update(info["clause_sources"])
                        yield ServerSentEvent(data=info, event="additional_info")
                    continue
                if event["method"] != "messages":
                    continue
                message, _ = event["params"]["data"]
                if isinstance(message, AIMessage):
                    text = message.text
                elif isinstance(message, dict) and message.get("event") == "content-block-delta":
                    text = message.get("delta", {}).get("text")
                else:
                    continue
                if text:
                    yield ServerSentEvent(data=text, event="message")

            output = await stream.output()
            interrupts = await stream.interrupts()

        if not interrupts and (sources or request.decision is not None):
            turn = latest_turn((output or {}).get("messages", []))
            answer = next(
                (msg for msg in reversed(turn) if isinstance(msg, AIMessage) and msg.text and not msg.tool_calls),
                None,
            )
            if answer is not None and answer.id:
                # 恢复执行时，确认前检索过的工具不会再次发出 custom 事件。
                resumed_sources = previous_tool_sources(turn) if request.decision else {}
                cited = {
                    source_id: source
                    for source_id, source in (resumed_sources | sources).items()
                    if f"[{source_id}]" in answer.text
                }
                if cited:
                    additional_info: AdditionalInfo = {"clause_sources": cited}
                    await self.agent.aupdate_state(
                        config, {"additional_info": {answer.id: additional_info}}
                    )
                    if resumed := {key: value for key, value in cited.items() if key not in sources}:
                        yield ServerSentEvent(data={"clause_sources": resumed}, event="additional_info")

        for item in interrupts:
            yield ServerSentEvent(data=item.value, event="interrupt")
        yield ServerSentEvent(data="END", event="done")


def latest_turn(messages: list[BaseMessage]) -> list[BaseMessage]:
    for index in range(len(messages) - 1, -1, -1):
        if isinstance(messages[index], HumanMessage):
            return messages[index + 1:]
    return []


def previous_tool_sources(messages: list[BaseMessage]) -> dict[str, ClauseSource]:
    sources: dict[str, ClauseSource] = {}
    for msg in messages:
        if isinstance(msg, ToolMessage) and msg.name == "query_product_clause" and isinstance(msg.content, str):
            try:
                result = json.loads(msg.content)
            except json.JSONDecodeError:
                continue
            if isinstance(result, dict):
                sources.update(result)
    return sources
