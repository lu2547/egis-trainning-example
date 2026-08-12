"""Milvus 连接生命周期 + collection schema 管理（检索逻辑在 core/query，不在此）。

collection 字段结构对齐 WeKnora：
id / embedding(dense) / content / content_sparse(BM25) / chunk_id /
knowledge_id / knowledge_base_id / tag_id(array) / is_enabled(bool) / file_name
BM25 function 必须显式配置 chinese analyzer，否则中文关键字检索失效。
"""

from __future__ import annotations

import logging

from pymilvus import DataType, Function, FunctionType, MilvusClient

logger = logging.getLogger(__name__)

_CONTENT_MAX_LEN = 65535
_VARCHAR_LEN = 256


class Milvus:
    """MilvusClient 薄封装：connect / close / collection 建删。"""

    def __init__(self, client: MilvusClient, dim: int) -> None:
        self.client = client
        self.dim = dim

    @classmethod
    def connect(cls, uri: str, dim: int = 1024) -> "Milvus":
        client = MilvusClient(uri=uri)
        logger.info("Milvus connected: %s (dim=%d)", uri, dim)
        return cls(client, dim)

    def close(self) -> None:
        self.client.close()
        logger.info("Milvus closed")

    # ── collection schema 管理 ──

    def _build_schema(self) -> "object":
        schema = self.client.create_schema(auto_id=False, enable_dynamic_field=False)
        schema.add_field("id", DataType.VARCHAR, is_primary=True, max_length=_VARCHAR_LEN)
        schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=self.dim)
        schema.add_field(
            "content",
            DataType.VARCHAR,
            max_length=_CONTENT_MAX_LEN,
            enable_analyzer=True,
            analyzer_params={"type": "chinese"},
            enable_match=True,
        )
        schema.add_field("content_sparse", DataType.SPARSE_FLOAT_VECTOR)
        schema.add_field("chunk_id", DataType.VARCHAR, max_length=_VARCHAR_LEN)
        schema.add_field("knowledge_id", DataType.VARCHAR, max_length=_VARCHAR_LEN)
        schema.add_field("knowledge_base_id", DataType.VARCHAR, max_length=_VARCHAR_LEN)
        schema.add_field(
            "tag_id",
            DataType.ARRAY,
            element_type=DataType.VARCHAR,
            max_capacity=16,
            max_length=_VARCHAR_LEN,
        )
        schema.add_field("is_enabled", DataType.BOOL)
        schema.add_field("file_name", DataType.VARCHAR, max_length=_VARCHAR_LEN)
        schema.add_function(
            Function(
                name="content_bm25",
                function_type=FunctionType.BM25,
                input_field_names=["content"],
                output_field_names=["content_sparse"],
            )
        )
        return schema

    def ensure_collection(self, name: str) -> None:
        """不存在则按 WeKnora 对齐 schema 创建（schema 创建后固定，变更需重建）。"""
        if self.client.has_collection(name):
            return
        schema = self._build_schema()
        index_params = self.client.prepare_index_params()
        index_params.add_index(
            field_name="embedding", index_type="AUTOINDEX", metric_type="COSINE"
        )
        index_params.add_index(
            field_name="content_sparse",
            index_type="SPARSE_INVERTED_INDEX",
            metric_type="BM25",
        )
        self.client.create_collection(
            collection_name=name, schema=schema, index_params=index_params
        )
        logger.info("Milvus collection created: %s", name)

    def drop_collection(self, name: str) -> None:
        if self.client.has_collection(name):
            self.client.drop_collection(name)
            logger.info("Milvus collection dropped: %s", name)

    def has_collection(self, name: str) -> bool:
        return bool(self.client.has_collection(name))
