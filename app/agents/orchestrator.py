from langgraph.types import Command
from langchain_core.messages import AIMessage, BaseMessage
from langgraph.constants import START,END
from langgraph.graph import StateGraph
from .intent_router import router
from .schemas import InsuranceAgentContext, InsuranceAgentState, Intent
from app.agents.chitchat import init_chitchat_agent
from app.agents.insurance_advisor import init_insurance_advisor


def find_previous_ai_message(messages: list[BaseMessage]) -> str:
    """查找本轮用户消息之前最近一条可展示的AI回复"""

    for message in reversed(messages[:-1]):
        # 跳过非AIMessage
        if not isinstance(message, AIMessage):
            continue
        # 跳过工具消息
        if message.tool_calls:
            continue
        # 如果是正常AIMessage，直接返回
        if message.text:
            return message.text
    # 如果是空消息
    return ""

# 1.意图识别节点
async def route_node(state:InsuranceAgentState) -> Command[Intent]:
    previous_workflow = state.get("active_workflow","")
    messages = state["messages"]
    query = messages[-1].text
    previous_ai_message = find_previous_ai_message(messages)
    context = f"上一轮工作流：{previous_workflow}\n 上一轮AI回复的消息：{previous_ai_message}"
    result = await router.route(query,context)
    if isinstance(result,str):
        return Command(
            update={
                "active_workflow": "chitchat",
                "previous_workflow": previous_workflow,
                "messages": [AIMessage(result)],
            },
            goto=END,
        )
    return Command(
        update={
            "active_workflow": result.intent,
            "previous_workflow": previous_workflow,
        },
        goto=result.intent,
    )

# 2.保险方案推荐咨询节点
def recommendation_node(state:InsuranceAgentState):

    return {"messages": [AIMessage("保险方案功能尚未完成")]}

# 3.理赔咨询节点
def claim_node(state:InsuranceAgentState):

    return {"messages": [AIMessage("理赔功能尚未完成")]}

# # 4.闲聊节点
# def chitchat_node(state:InsuranceAgentState):
#
#     return {"messages": [AIMessage("hi")]}


# 5.人工节点
def human_handoff_node(state:InsuranceAgentState):
    return {"messages": [AIMessage("已转人工")]}


# 6.fallback节点
def fallback_node(state:InsuranceAgentState):
    return {"messages": [AIMessage("无法识别您的意图，请再说一遍~~")]}

# 创建graph，用edge连node
async def init_insurance_agent(checkpointer):
    builder = StateGraph(InsuranceAgentState, context_schema=InsuranceAgentContext)
    builder.add_node("route", route_node)
    builder.add_node("recommendation_plan", init_insurance_advisor())
    builder.add_node("claim", claim_node)
    builder.add_node("chitchat", init_chitchat_agent())
    builder.add_node("human_handoff", human_handoff_node)
    builder.add_node("fallback", fallback_node)

    builder.add_edge(START,"route")
    builder.add_edge("recommendation_plan",END)
    builder.add_edge("claim",END)
    builder.add_edge("chitchat",END)
    builder.add_edge("human_handoff",END)
    builder.add_edge("fallback",END)

    return builder.compile(checkpointer=checkpointer)

