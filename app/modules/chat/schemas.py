from typing import Literal, Self
from uuid import UUID
from pydantic import Field, model_validator
from app.common.schemas import BaseSchema


class PlanDecision(BaseSchema):
    action: Literal["approve", "reject"]
    reject_reason: str | None = None


class ChatRequest(BaseSchema):
    thread_id: UUID
    message: str | None = Field(default=None, min_length=1)
    decision: PlanDecision | None = None

    @model_validator(mode="after")
    def validate_input(self) -> Self:
        if (self.message is None) == (self.decision is None):
            raise ValueError("请提交一条消息或一个方案确认结果")
        return self

