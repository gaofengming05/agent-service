from uuid import UUID

from langchain_milvus import Milvus
from pymilvus import Function, FunctionType

from app.infra.database import AsyncSessionFactory
from app.rag.models import ParentChunk
from app.rag.repository import ParentChunkRepository


def create_reranker(query: str) -> Function:
    """milvus的reranker function，这里采用ali的重排模型"""
    return Function(
        name="dashscope_semantic_ranker",
        input_field_names=["text"],
        function_type=FunctionType.RERANK,
        params={
            "reranker": "model",
            "provider": "ali",
            "model_name": "gte-rerank-v2",
            "queries": [query],
            "max_client_batch_size": 5,
        },
    )

class ParentChunkRetriever:

    def __init__(self,vector_store: Milvus):
        self._vector_store = vector_store


    async def retrieve(self, query: str, k: int, product_id: int) -> list[ParentChunk]:
        child_chunks = await self._vector_store.asimilarity_search(
            query,
            k=k,
            fetch_k=10,
            expr=f"product_id == {product_id}",
            reranker=create_reranker(query),
        )

        parent_ids = list(
            dict.fromkeys(
                UUID(child.metadata["parent_id"])
                for child in child_chunks
                if child.metadata.get("parent_id")
            )
        )

        if not parent_ids:
            return []

        async with AsyncSessionFactory() as session:
            repository = ParentChunkRepository(session)
            parent_chunks = await repository.query_by_ids(parent_ids)

        parent_chunk_map = {parent.id: parent for parent in parent_chunks}

        return [
            parent_chunk_map[parent_id]
            for parent_id in parent_ids
            if parent_id in parent_chunk_map
        ]













