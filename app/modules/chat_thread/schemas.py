from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import Field,field_validator
from app.agents.schemas import AdditionalInfo
from app.common.schemas import BaseSchema
from app.modules.insurance_plan.schemas import InsurancePlanCreate

class ChatThreadCreate(BaseSchema):
    """创建会话请求"""
    title: str = Field(default="新会话",min_length=1,max_length=200)

    @field_validator("title", mode="before")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        return value.strip()


class ChatThreadResponse(BaseSchema):
    """响应会话"""
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime

class ChatMessageResponse(BaseSchema):
    """历史消息"""

    role: Literal["user", "assistant"]
    content: str
    additional_info: AdditionalInfo | None = None


class PlanInterruptResponse(BaseSchema):
    plan: InsurancePlanCreate
    confirm_info: str
    action: list[Literal["approve", "reject"]]


class ChatHistoryResponse(BaseSchema):
    """会话历史响应"""

    thread_id: UUID
    messages: list[ChatMessageResponse]
    interrupt: PlanInterruptResponse | None = None




