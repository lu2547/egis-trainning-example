"""初始化 egis-knowledge 所需的 Milvus collection。

创建三个共享 collection（schema 与 milvus_client.py 完全一致）:
  - ek_personal_shared   个人库共享 collection
  - ek_experience         经验库
  - ek_summary            摘要库

schema 要点:
  - BM25 function 必须配置 chinese analyzer（analyzer_params type=chinese）,
    否则默认 standard 分词器会把中文拆成单字, 关键字检索失效。
  - embedding:   AUTOINDEX + COSINE
  - content_sparse: SPARSE_INVERTED_INDEX + BM25（BM25 function 自动生成）
  - tag_id: ARRAY<VARCHAR> max_capacity=16

用法:
    # 默认创建（如已存在则跳过）
    python scripts/init_milvus_collections.py

    # 指定 Milvus 地址和向量维度
    python scripts/init_milvus_collections.py --uri http://localhost:19530 --dim 1024

    # 删除重建（危险！会丢失数据）
    python scripts/init_milvus_collections.py --drop

环境变量（与 .env 对齐, 命令行参数优先）:
    EK_MILVUS_URI             默认 http://localhost:19530
    EK_PERSONAL_COLLECTION    默认 ek_personal_shared
    EK_EXPERIENCE_COLLECTION  默认 ek_experience
    EK_SUMMARY_COLLECTION     默认 ek_summary
    RAG_EMBEDDING_DIMENSION   默认 1024
"""

from __future__ import annotations

import argparse
import os
import sys

from pymilvus import DataType, Function, FunctionType, MilvusClient

_CONTENT_MAX_LEN = 65535
_VARCHAR_LEN = 256


def build_schema(client: MilvusClient, dim: int):
    """构建 collection schema（与 milvus_client.py _build_schema 完全一致）。"""
    schema = client.create_schema(auto_id=False, enable_dynamic_field=False)
    schema.add_field("id", DataType.VARCHAR, is_primary=True, max_length=_VARCHAR_LEN)
    schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=dim)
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


def ensure_collection(
    client: MilvusClient, name: str, dim: int, *, drop: bool = False
) -> None:
    """创建单个 collection（不存在则建, 存在则跳过或先删重建）。"""
    exists = client.has_collection(name)

    if exists and drop:
        print(f"  [WARN] 删除已有 collection: {name}")
        client.drop_collection(name)
        exists = False

    if exists:
        print(f"  [SKIP] collection '{name}' 已存在")
        return

    schema = build_schema(client, dim)
    index_params = client.prepare_index_params()
    index_params.add_index(
        field_name="embedding", index_type="AUTOINDEX", metric_type="COSINE"
    )
    index_params.add_index(
        field_name="content_sparse",
        index_type="SPARSE_INVERTED_INDEX",
        metric_type="BM25",
    )
    client.create_collection(
        collection_name=name, schema=schema, index_params=index_params
    )
    print(f"  [OK] collection '{name}' 创建成功 (dim={dim})")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="初始化 egis-knowledge Milvus collection"
    )
    parser.add_argument(
        "--uri",
        default=os.getenv("EK_MILVUS_URI", "http://localhost:19530"),
        help="Milvus 连接地址 (默认 http://localhost:19530)",
    )
    parser.add_argument(
        "--dim",
        type=int,
        default=int(os.getenv("RAG_EMBEDDING_DIMENSION", "1024")),
        help="向量维度 (默认 1024, 对应 text-embedding-v4)",
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="先删除已有 collection 再重建（危险！会丢失数据）",
    )
    args = parser.parse_args()

    collections = [
        os.getenv("EK_PERSONAL_COLLECTION", "ek_personal_shared"),
        os.getenv("EK_EXPERIENCE_COLLECTION", "ek_experience"),
        os.getenv("EK_SUMMARY_COLLECTION", "ek_summary"),
    ]

    print(f"[INFO] 连接 Milvus: {args.uri} (dim={args.dim})")
    client = MilvusClient(uri=args.uri)

    for name in collections:
        print(f"[INFO] 处理 collection: {name}")
        ensure_collection(client, name, args.dim, drop=args.drop)

    print(f"\n[DONE] 共处理 {len(collections)} 个 collection: {collections}")
    client.close()
    sys.exit(0)


if __name__ == "__main__":
    main()
