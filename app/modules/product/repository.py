from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal
from .models import Product


class ProductRepository:

    def __init__(self,session:AsyncSession):
        self.session = session

    async def query_by_category_page(
            self,
            page: int,
            page_size: int,
            category: str | None = None
    ) ->tuple[list[Product],int]:
        # 1.组装查询条件
        # 1.1.默认只查询active状态的产品
        conditions = [Product.status == 'active']
        # 1.2.如果有category，则添加category过滤
        if category:
            conditions.append(Product.category == category)
        total = await self.session.scalar(
            select(func.count(Product.id)).where(*conditions)
        )
        total = total or 0
        # 2.查询产品列表
        products = await self.session.execute(
            select(Product).where(*conditions).order_by(Product.id.asc()).offset((page - 1) * page_size).limit(page_size)
        )
        return list(products.scalars().all()),total


    async def find_active_by_id(self, product_id: int) -> Product | None:
        statement = select(Product).where(Product.id == product_id, Product.status == "active")
        return await self.session.scalar(statement)

    async def find_candidates(
            self,
            categories: list[str],
            premium_min: Decimal | None,
            limit_per_category: int
    ) -> list[Product]:
        # 每个险种查limit_per_category条，所以先定义list，收集结果
        candidate_products: list[Product] = []

        # 利用dict去重，并保留调用方传入的险种顺序，然后遍历逐个查询
        for category in dict.fromkeys(categories):
            conditions = [
                Product.status == "active",
                Product.category == category,
            ]
            if premium_min is not None:
                conditions.append(Product.min_premium < premium_min)

            products = await self.session.scalars(
                select(Product)
                .where(*conditions)
                .order_by(
                    Product.min_premium.asc().nullslast(),
                    Product.id.asc(),
                )
                .limit(limit_per_category)
            )
            candidate_products.extend(products.all())

        return candidate_products
















