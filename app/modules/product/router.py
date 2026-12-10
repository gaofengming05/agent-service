
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal
from app.infra.database import get_session
from app.modules.user.session import CurrentUser
from app.modules.product.schemas import DemoOrderResponse, ProductResponse, ProductPageResponse
from app.modules.product.service import ProductService
from typing import Annotated

router = APIRouter(prefix="/api/v1/products",tags=["产品管理的相关接口"])

def get_product_service(session: AsyncSession = Depends(get_session)):
    return ProductService(session)


@router.get("",response_model=ProductPageResponse)
async def list_products(
        page: int = Query(default=1,ge=1),
        category: str | None = None,
        service: ProductService = Depends(get_product_service)
):
    return await service.list_products(page,category)


@router.post("/{product_id}/demo-order")
async def confirm_demo_order(
    product_id: Annotated[int, Path(gt=0, le=2**63 - 1)],
    _user: CurrentUser,
    service: ProductService = Depends(get_product_service),
) -> DemoOrderResponse:
    await service.confirm_demo_order(product_id)
    return DemoOrderResponse()


@router.get("/candidates")
async def list_candidates(
        categories: list[str] = Query(min_length=1),
        premium_min: Decimal | None = None,
        limit_per_category: int = 5,
        service: ProductService = Depends(get_product_service)
) -> list[ProductResponse]:
    return await service.list_candidates(
        categories=categories,
        premium_min=premium_min,
        limit_per_category=limit_per_category
    )



