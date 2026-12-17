
from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from langgraph.graph import MessagesState
from pydantic import BaseModel, Field


@dataclass(frozen=True)
class InsuranceAgentContext:
    """保险顾问Agent运行时上下文"""

    user_id: int

# 路由意图常量
Intent = Literal[
    "chitchat",
    "recommendation_plan",
    "claim",
    "human_handoff",
    "fallback",
]


class RouteResult(BaseModel):
    """意图识别结果"""

    intent: Intent = Field(description="本轮消息应该进入的工作流")
    reason: str = Field(description="判断该意图的理由")


class ClauseSource(TypedDict):
    product_id: int
    clause_name: str
    section_path: list[str]
    content: str


class AdditionalInfo(TypedDict):
    clause_sources: dict[str, ClauseSource]


def merge_additional_info(
    left: dict[str, AdditionalInfo],
    right: dict[str, AdditionalInfo],
) -> dict[str, AdditionalInfo]:
    """按 AI 消息 ID 保存各轮的引用信息。"""
    return {**left, **right}


class InsuranceAgentState(MessagesState):
    """保险顾问主Graph状态"""

    previous_workflow: Intent
    active_workflow: Intent
    additional_info: Annotated[dict[str, AdditionalInfo], merge_additional_info]
