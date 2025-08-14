from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional, Any
import json
import logging
from app.models import GraphData, Node, Edge, ViewType
from app.database import get_db_client

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/initial", response_model=GraphData)
async def get_initial_graph(
    view_type: ViewType = Query(..., description="View type: community or entity"),
    entity_type: Optional[str] = Query(None, description="Entity type when view_type is entity"),
    client: Any = Depends(get_db_client),
):
    try:
        if view_type == ViewType.community:
            return await _get_community_view(client)
        elif view_type == ViewType.entity:
            if not entity_type:
                raise HTTPException(status_code=400, detail="entity_type is required when view_type is entity")
            return await _get_entity_view(client, entity_type)
        else:
            raise HTTPException(status_code=400, detail="Invalid view_type")
    except Exception as e:
        logger.error(f"Error getting initial graph: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _get_community_view(client: Any) -> GraphData:
    query = """
    query {
        communities(func: type(Community)) @filter(eq(level, 0)) {
            uid
            id
            title
            level
        }
    }
    """

    txn = client.txn(read_only=True)
    try:
        res = txn.query(query)
        data = json.loads(res.json)

        nodes = []
        for community in data.get("communities", []):
            nodes.append(
                Node(
                    id=community.get("id", community.get("uid", "")),
                    label=community.get("title", f"Community {community.get('id', '')}"),
                    type="Community",
                )
            )

        return GraphData(nodes=nodes, edges=[])
    finally:
        txn.discard()


async def _get_entity_view(client: Any, entity_type: str) -> GraphData:
    query = f"""
    query {{
        entities(func: type(Entity)) @filter(eq(type, "{entity_type}")) {{
            uid
            id
            title
            type
        }}
    }}
    """

    txn = client.txn(read_only=True)
    try:
        res = txn.query(query)
        data = json.loads(res.json)

        nodes = []
        edges = []

        for entity in data.get("entities", []):
            entity_id = entity.get("id", entity.get("uid", ""))
            nodes.append(Node(id=entity_id, label=entity.get("title", f"{entity_type} {entity_id}"), type=entity_type))

            children_query = f"""
            query {{
                children(func: eq(source, "{entity_id}")) {{
                    target
                    target_entity: @reverse(relationships) {{
                        uid
                        id
                        title
                        type
                    }}
                }}
            }}
            """

            children_res = txn.query(children_query)
            children_data = json.loads(children_res.json)

            for relationship in children_data.get("children", []):
                target_entity = relationship.get("target_entity")
                if target_entity:
                    target_id = target_entity.get("id", target_entity.get("uid", ""))
                    if target_id:
                        child_node = Node(
                            id=target_id,
                            label=target_entity.get("title", f"{target_entity.get('type', 'Entity')} {target_id}"),
                            type=target_entity.get("type", "Entity"),
                        )
                        if child_node not in nodes:
                            nodes.append(child_node)

                        edges.append(Edge(source=entity_id, target=target_id))

        return GraphData(nodes=nodes, edges=edges)
    finally:
        txn.discard()


@router.get("/children/{node_id}", response_model=GraphData)
async def get_children(node_id: str, client: Any = Depends(get_db_client)):
    try:
        # 同时兼容业务 id 与 dgraph uid(形如 0x...)
        is_uid = node_id.startswith("0x")
        if is_uid:
            node_type_query = f"""
            query {{
                node(func: uid({node_id})) {{
                    uid
                    dgraph.type
                    id
                    title
                }}
            }}
            """
        else:
            node_type_query = f"""
            query {{
                node(func: eq(id, "{node_id}")) {{
                    uid
                    dgraph.type
                    id
                    title
                }}
            }}
            """

        txn = client.txn(read_only=True)
        try:
            res = txn.query(node_type_query)
            data = json.loads(res.json)

            if not data.get("node"):
                raise HTTPException(status_code=404, detail="Node not found")

            node = data["node"][0]
            node_types = node.get("dgraph.type", [])
            node_uid = node.get("uid", node_id)
            node_id_prop = node.get("id", node_uid)

            if "Community" in node_types:
                return await _get_community_children(client, node_uid, node_id_prop, txn)
            elif "Entity" in node_types:
                # 实体的子节点查询依赖关系中的 source 为业务 id，因此传入实体的 id 属性
                return await _get_entity_children(client, node_uid, node_id_prop, txn)
            else:
                raise HTTPException(status_code=400, detail="Node type not supported for children query")
        finally:
            txn.discard()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting children for node {node_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _get_community_children(client: Any, community_uid: str, community_id: str, txn) -> GraphData:
    # 通过社区 uid 作为查询根，展开子社区与实体
    query = f"""
    query {{
        community(func: uid({community_uid})) {{
            uid
            id
            entity_ids
            # 获取所有子社区
            child_communities {{
                uid
                id
                title
                type: dgraph.type
            }}
            # 有些数据可能把 child_communities 边写在子节点上，需用反向获取
            child_communities_reverse: ~child_communities {{
                uid
                id
                title
                type: dgraph.type
            }}
            # 获取所有包含的实体（前向边）
            entities {{
                uid
                id
                title
                type
            }}
            # 若关系被写在实体端(entities 指向 community)，使用反向边收集
            entities_reverse: ~entities {{
                uid
                id
                title
                type
            }}
            # 通过文本单元两跳获得实体：Community -> TextUnit -> Entity
            text_units {{
                uid
                id
                entities {{
                    uid
                    id
                    title
                    type
                }}
            }}
            # 如果文本单元与社区的边写在 TextUnit 端（communities），使用反向边
            text_units_reverse: ~communities {{
                uid
                id
                entities {{
                    uid
                    id
                    title
                    type
                }}
            }}
        }}
    }}
    """

    res = txn.query(query)
    data = json.loads(res.json)

    nodes = []
    edges = []

    if data.get("community"):
        community_data = data["community"][0]

        # 处理子社区（合并正反向）
        child_communities = community_data.get("child_communities", [])
        child_communities += community_data.get("child_communities_reverse", [])
        for child in child_communities:
            child_id = child.get("id", child.get("uid", ""))
            # 从 dgraph.type 列表中提取类型，默认为 "Community"
            node_type = next((t for t in child.get("type", []) if t != "dgraph.type"), "Community")

            nodes.append(
                Node(
                    id=child_id,
                    label=child.get("title", f"Community {child_id}"),
                    type=node_type,
                )
            )
            edges.append(Edge(source=community_id, target=child_id))

        # 处理实体（合并正反向 + 通过 TextUnit 两跳）
        entities_direct = community_data.get("entities", []) + community_data.get("entities_reverse", [])
        # 通过 text_units 两跳抽取实体
        tu_entities = []
        for tu in community_data.get("text_units", []) + community_data.get("text_units_reverse", []):
            for e in tu.get("entities", []) or []:
                tu_entities.append(e)

        # 兜底：通过 entity_ids 反查实体
        entities_by_ids = []
        entity_ids = community_data.get("entity_ids", [])
        if entity_ids:
            # 构建按 entity_ids 查询实体的 DQL
            entity_ids_str = '", "'.join(entity_ids)
            entities_query = f"""
            query {{
                entities(func: eq(id, ["{entity_ids_str}"])) @filter(type(Entity)) {{
                    uid
                    id
                    title
                    type
                }}
            }}
            """
            try:
                entities_res = txn.query(entities_query)
                entities_data = json.loads(entities_res.json)
                entities_by_ids = entities_data.get("entities", [])
            except Exception as e:
                logger.warning(f"Failed to query entities by entity_ids: {e}")

        # 合并并去重（按 id 或 uid）
        seen_ids = set()
        merged_entities = []
        for e in entities_direct + tu_entities + entities_by_ids:
            eid = e.get("id") or e.get("uid")
            if not eid or eid in seen_ids:
                continue
            seen_ids.add(eid)
            merged_entities.append(e)

        for entity in merged_entities:
            entity_id = entity.get("id", entity.get("uid", ""))
            nodes.append(
                Node(
                    id=entity_id,
                    label=entity.get("title", f"{entity.get('type', 'Entity')} {entity_id}"),
                    type=entity.get("type", "Entity"),
                )
            )
            edges.append(Edge(source=community_id, target=entity_id))

    return GraphData(nodes=nodes, edges=edges)


async def _get_entity_children(client: Any, entity_uid: str, entity_id: str, txn) -> GraphData:
    # 关系的 source/target 使用业务 id 存储，因此这里用 entity_id 过滤
    query = f"""
    query {{
        relationships(func: eq(source, "{entity_id}")) {{
            target
            description
            target_entity: @reverse(relationships) {{
                uid
                id
                title
                type
            }}
        }}
    }}
    """

    res = txn.query(query)
    data = json.loads(res.json)

    nodes = []
    edges = []

    for relationship in data.get("relationships", []):
        target_entity = relationship.get("target_entity")
        if target_entity:
            target_id = target_entity.get("id", target_entity.get("uid", ""))
            if target_id:
                nodes.append(
                    Node(
                        id=target_id,
                        label=target_entity.get("title", f"{target_entity.get('type', 'Entity')} {target_id}"),
                        type=target_entity.get("type", "Entity"),
                    )
                )

                edges.append(Edge(source=entity_id, target=target_id, label=relationship.get("description", "")))

    return GraphData(nodes=nodes, edges=edges)


@router.get("/related/{entity_id}", response_model=GraphData)
async def get_related_entities(entity_id: str, client: Any = Depends(get_db_client)):
    try:
        query = f"""
        query {{
            entity(func: eq(id, "{entity_id}")) {{
                related_entities {{
                    uid
                    id
                    title
                    type
                }}
            }}
        }}
        """

        txn = client.txn(read_only=True)
        try:
            res = txn.query(query)
            data = json.loads(res.json)

            nodes = []
            edges = []

            if data.get("entity"):
                entity = data["entity"][0]
                related_entities = entity.get("related_entities", [])

                for related_entity in related_entities:
                    related_id = related_entity.get("id", related_entity.get("uid", ""))
                    if related_id:
                        nodes.append(
                            Node(
                                id=related_id,
                                label=related_entity.get(
                                    "title", f"{related_entity.get('type', 'Entity')} {related_id}"
                                ),
                                type=related_entity.get("type", "Entity"),
                            )
                        )

                        edges.append(Edge(source=entity_id, target=related_id, label="related"))

            return GraphData(nodes=nodes, edges=edges)
        finally:
            txn.discard()
    except Exception as e:
        logger.error(f"Error getting related entities for {entity_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
