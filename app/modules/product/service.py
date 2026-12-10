from .models import Product
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal
from .repository import ProductRepository
from .exceptions import ProductPageOutOfRangeError, ProductUnavailableError
from .schemas import ProductPageResponse

PRODUCT_PAGE_SIZE = 10

class ProductService:

    def __init__(self,session: AsyncSession):
        self.session = session
        self.repository = ProductRepository(session)
    async def list_products(
            self,
            page: int = 1,
            category: str | None = None
    ) ->ProductPageResponse:
        page_size = PRODUCT_PAGE_SIZE
        products,total = await self.repository.query_by_category_page(page,page_size,category)
        total_pages = (total + page_size - 1) // page_size
        if page > max(total_pages, 1):
            raise ProductPageOutOfRangeError()
        return ProductPageResponse(
            items=products,
            page=page,
            page_size=page_size,
            total =total,
            total_pages=total_pages,
        )


    async def confirm_demo_order(self, product_id: int) -> None:
        product = await self.repository.find_active_by_id(product_id)
        if product is None:
            raise ProductUnavailableError()

    async def list_candidates(
            self,
            categories: list[str],
            premium_min: Decimal | None,
            limit_per_category: int
    ) -> list[Product]:
        return await self.repository.find_candidates(
            categories=categories,
            premium_min=premium_min,
            limit_per_category=limit_per_category,
        )













