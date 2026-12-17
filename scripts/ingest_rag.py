"""逐页查询在售产品，用保险条款构建 RAG 知识库。"""

import asyncio
from contextlib import AsyncExitStack

from langchain_milvus import BM25BuiltInFunction, Milvus
from langchain_ollama import OllamaEmbeddings

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.infra.database import AsyncSessionFactory, close_database
from app.modules.product.models import Product
from app.modules.product.schemas import ProductResponse
from app.modules.product.service import ProductService
from app.rag.pipeline import RAGPipeline

logger = get_logger(__name__)


async def load_products() -> list[ProductResponse]:
    async with AsyncSessionFactory() as session:
        service = ProductService(session)
        first_page = await service.list_products(page=1)
        products = list(first_page.items)

        for page in range(2, first_page.total_pages + 1):
            result = await service.list_products(page=page)
            products.extend(result.items)

    return products


async def main() -> None:
    configure_logging(settings.logging.level)

    async with AsyncExitStack() as resources:
        resources.push_async_callback(close_database)

        embeddings = OllamaEmbeddings(model="qwen3-embedding:0.6b", dimensions=1024)
        vector_store = Milvus(
            embedding_function=embeddings,
            collection_name="insurance_collection",
            builtin_function=BM25BuiltInFunction(analyzer_params={"type": "chinese"}),
            vector_field=["dense", "sparse"],
            connection_args={"uri": settings.rag.milvus_url},
            auto_id=True,
        )
        resources.callback(vector_store.client.close)

        pipeline = RAGPipeline(vector_store)
        resources.callback(pipeline.close)

        products = await load_products()
        logger.info("已查询在售产品", count=len(products))

        failed_product_ids: list[int] = []
        for product in products:
            logger.info("开始导入保险条款", product_id=product.id, name=product.name)
            try:
                # 分页接口返回 ProductResponse，转换成 Pipeline 接收的 Product 对象。
                await pipeline.ingest(Product(**product.model_dump()))
            except Exception:
                failed_product_ids.append(product.id)
                logger.exception("保险条款导入失败", product_id=product.id, name=product.name)
            else:
                logger.info("保险条款导入完成", product_id=product.id, name=product.name)

        logger.info(
            "RAG 知识库导入结束",
            succeeded=len(products) - len(failed_product_ids),
            failed_product_ids=failed_product_ids,
        )
        if failed_product_ids:
            raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
