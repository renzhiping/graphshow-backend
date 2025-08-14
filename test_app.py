from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.models import GraphData, Node, Edge, NodeDetails

app = FastAPI(
    title="Graph Knowledge API",
    description="API for visualizing knowledge graphs stored in Dgraph",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Graph Knowledge API is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Graph Knowledge API"}

@app.get("/api/graph/initial")
async def get_initial_graph_test():
    return GraphData(
        nodes=[
            Node(id="test1", label="Test Node 1", type="Community"),
            Node(id="test2", label="Test Node 2", type="Entity")
        ],
        edges=[
            Edge(source="test1", target="test2", label="test_relation")
        ]
    )

@app.get("/api/details/{node_id}")
async def get_node_details_test(node_id: str):
    return NodeDetails(
        id=node_id,
        type="Test",
        data={"title": f"Test Node {node_id}", "description": "This is a test node"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)