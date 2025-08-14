from pydantic import BaseModel
from typing import List, Optional, Any, Dict
from enum import Enum

class ViewType(str, Enum):
    community = "community"
    entity = "entity"

class NodeType(str, Enum):
    book = "Book"
    chapter = "Chapter"
    section = "Section"
    knowledge_point = "KnowledgePoint"
    community = "Community"
    entity = "Entity"
    document = "Document"
    text_unit = "TextUnit"

class Node(BaseModel):
    id: str
    label: str
    type: str

class Edge(BaseModel):
    source: str
    target: str
    label: Optional[str] = None

class GraphData(BaseModel):
    nodes: List[Node]
    edges: List[Edge]

class NodeDetails(BaseModel):
    id: str
    type: str
    data: Dict[str, Any]

class InitialGraphRequest(BaseModel):
    view_type: ViewType
    entity_type: Optional[str] = None