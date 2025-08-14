from fastapi import APIRouter, HTTPException, Depends
from typing import Any
import json
import logging
from app.models import NodeDetails
from app.database import get_db_client

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/{node_id}", response_model=NodeDetails)
async def get_node_details(node_id: str, client: Any = Depends(get_db_client)):
    try:
        query = f"""
        query {{
            node(func: eq(id, "{node_id}")) {{
                uid
                dgraph.type
                id
                title
                description
                type
                frequency
                degree
                summary
                findings
                explanation
                text
            }}
        }}
        """

        txn = client.txn(read_only=True)
        try:
            res = txn.query(query)
            data = json.loads(res.json)

            if not data.get("node"):
                raise HTTPException(status_code=404, detail="Node not found")

            node = data["node"][0]
            node_types = node.get("dgraph.type", [])

            if "Community" in node_types:
                return await _get_community_details(client, node_id, node, txn)
            elif "Entity" in node_types:
                return _get_entity_details(node)
            elif "Document" in node_types:
                return _get_document_details(node)
            elif "TextUnit" in node_types:
                return _get_text_unit_details(node)
            else:
                return _get_generic_details(node)
        finally:
            txn.discard()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting details for node {node_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _get_community_details(client: Any, community_id: str, node: dict, txn) -> NodeDetails:
    # 首先获取Community节点的human_readable_id
    community_info_query = f"""
    query {{
        community(func: eq(id, "{community_id}")) {{
            uid
            id
            human_readable_id
            title
            level
            community  # 获取这个关键的整型字段
        }}
    }}
    """
    community_res = txn.query(community_info_query)
    community_data = json.loads(community_res.json)

    if not community_data.get("community"):
        raise HTTPException(status_code=404, detail=f"Community with id {community_id} not found")

    community_node_data = community_data["community"][0]
    community_int_id = community_node_data.get("community")

    if community_int_id is None:
        raise HTTPException(status_code=404, detail=f"Community {community_id} is missing the 'community' integer field.")

    # 现在，使用这个整数ID来查询对应的 CommunityReport
    community_report_query = f"""
    query {{
        reports(func: eq(community, {community_int_id})) @filter(type(CommunityReport)) {{
            uid
            title
            summary
            findings
            explanation
            rating
            level
            full_content
        }}
    }}
    """
    report_res = txn.query(community_report_query)
    report_data = json.loads(report_res.json)

    details_data = {
        "title": community_node_data.get("title", f"Community {community_id}"),
        "id": community_id,
        "human_readable_id": community_node_data.get("human_readable_id"),
        "level": community_node_data.get("level", 0),
    }

    if report_data.get("reports"):
        report = report_data["reports"][0]
        details_data.update(
            {
                "title": report.get("title", details_data["title"]), # 使用Report的标题
                "summary": report.get("summary", ""),
                "findings": report.get("findings", "").split("\n") if report.get("findings") else [],
                "explanation": report.get("explanation", ""),
                "rating": report.get("rating", 0),
                "full_content": report.get("full_content", ""),
            }
        )
    else:
        logger.warning(f"No CommunityReport found for community with int_id: {community_int_id}")

    return NodeDetails(id=community_id, type="Community", data=details_data)


def _get_entity_details(node: dict) -> NodeDetails:
    entity_id = node.get("id", node.get("uid", ""))

    details_data = {
        "title": node.get("title", f"Entity {entity_id}"),
        "entityType": node.get("type", "Entity"),
        "description": node.get("description", ""),
        "frequency": node.get("frequency", 0),
        "degree": node.get("degree", 0),
    }

    # 调试日志：打印返回值
    try:
        response_preview = {
            "id": entity_id,
            "type": "Entity",
            "data": details_data,
        }
        logger.info("Details API response: %s", json.dumps(response_preview, ensure_ascii=False))
    except Exception as log_err:
        logger.warning(f"Failed to log details response: {log_err}")

    return NodeDetails(id=entity_id, type="Entity", data=details_data)


def _get_document_details(node: dict) -> NodeDetails:
    doc_id = node.get("id", node.get("uid", ""))

    details_data = {
        "title": node.get("title", f"Document {doc_id}"),
        "text": node.get("text", ""),
        "description": node.get("description", ""),
    }

    # 调试日志：打印返回值
    try:
        response_preview = {
            "id": doc_id,
            "type": "Document",
            "data": details_data,
        }
        logger.info("Details API response: %s", json.dumps(response_preview, ensure_ascii=False))
    except Exception as log_err:
        logger.warning(f"Failed to log details response: {log_err}")

    return NodeDetails(id=doc_id, type="Document", data=details_data)


def _get_text_unit_details(node: dict) -> NodeDetails:
    text_unit_id = node.get("id", node.get("uid", ""))

    details_data = {"text": node.get("text", ""), "description": node.get("description", "")}

    # 调试日志：打印返回值
    try:
        response_preview = {
            "id": text_unit_id,
            "type": "TextUnit",
            "data": details_data,
        }
        logger.info("Details API response: %s", json.dumps(response_preview, ensure_ascii=False))
    except Exception as log_err:
        logger.warning(f"Failed to log details response: {log_err}")

    return NodeDetails(id=text_unit_id, type="TextUnit", data=details_data)


def _get_generic_details(node: dict) -> NodeDetails:
    node_id = node.get("id", node.get("uid", ""))

    details_data = {
        "title": node.get("title", f"Node {node_id}"),
        "description": node.get("description", ""),
        "text": node.get("text", ""),
    }

    # 调试日志：打印返回值
    try:
        response_preview = {
            "id": node_id,
            "type": "Unknown",
            "data": details_data,
        }
        logger.info("Details API response: %s", json.dumps(response_preview, ensure_ascii=False))
    except Exception as log_err:
        logger.warning(f"Failed to log details response: {log_err}")

    return NodeDetails(id=node_id, type="Unknown", data=details_data)
