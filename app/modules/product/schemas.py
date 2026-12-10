from decimal import Decimal

from pydantic import field_validator

from app.common.schemas import BaseSchema

class ProductResponse(BaseSchema):
    """保险产品响应结果"""

    id: int
    name: str
    clause_name: str
    category: str
    insurer: str
    image_url: str | None
    description: str | None
    min_premium: Decimal | None
    max_premium: Decimal | None
    target_group: str | None
    highlights: list[str]
    status: str

    @field_validator("highlights", mode="before")
    @classmethod
    def normalize_highlights(cls, value: list[str] | None) -> list[str]:
        return value or []


class ProductPageResponse(BaseSchema):
    """产品分页查询结果"""

    items: list[ProductResponse]
    page: int
    page_size: int
    total: int
    total_pages: int


class DemoOrderResponse(BaseSchema):
    message: str = "下单成功"
