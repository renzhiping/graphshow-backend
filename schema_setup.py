#!/usr/bin/env python3
"""
Dgraph Schema Setup Script
用于设置 Dgraph 数据库模式和索引
"""

import pydgraph
import json
import logging
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def setup_schema():
    """设置 Dgraph 数据库模式和索引"""
    try:
        # 连接到 Dgraph
        stub = pydgraph.DgraphClientStub(settings.dgraph_host)
        client = pydgraph.DgraphClient(stub)

        # 定义模式
        schema = """
        # 基础字段索引
        id: string @index(exact) .
        title: string @index(fulltext, trigram) .
        description: string @index(fulltext) .
        type: string @index(exact) .
        text: string @index(fulltext) .
        
        # Community 相关字段
        community: string @index(exact) .
        human_readable_id: string @index(exact) .
        level: int @index(int) .
        
        # CommunityReport 相关字段
        summary: string @index(fulltext) .
        findings: string @index(fulltext) .
        explanation: string @index(fulltext) .
        rating: float @index(float) .
        full_content: string @index(fulltext) .
        
        # Entity 相关字段
        frequency: int @index(int) .
        degree: int @index(int) .
        
        # 类型定义
        type Community {
            id: string
            title: string
            description: string
            human_readable_id: string
            level: int
        }
        
        type CommunityReport {
            community: string
            title: string
            summary: string
            findings: string
            explanation: string
            rating: float
            level: int
            full_content: string
        }
        
        type Entity {
            id: string
            title: string
            description: string
            type: string
            frequency: int
            degree: int
        }
        
        type Document {
            id: string
            title: string
            text: string
            description: string
        }
        
        type TextUnit {
            id: string
            text: string
            description: string
        }
        """

        # 应用模式
        operation = pydgraph.Operation(schema=schema)
        client.alter(operation)

        logger.info("数据库模式设置成功！")
        logger.info("已为 community 字段添加 exact 索引")

        # 验证模式
        query = "schema {}"
        txn = client.txn(read_only=True)
        try:
            result = txn.query(query)
            schema_data = json.loads(result.json)
            logger.info("当前数据库模式：")
            logger.info(json.dumps(schema_data, indent=2, ensure_ascii=False))
        finally:
            txn.discard()

    except Exception as e:
        logger.error(f"设置数据库模式时发生错误: {e}")
        raise
    finally:
        # 关闭连接 - DgraphClient 没有 close() 方法，需要关闭底层的 stub
        stub.close()


if __name__ == "__main__":
    setup_schema()
