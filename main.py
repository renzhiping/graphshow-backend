from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import graph, details
from app.config import settings
from app.exceptions import GraphAPIException, graph_exception_handler, general_exception_handler
from app.logging_config import setup_logging

setup_logging()

app = FastAPI(
    title="Graph Knowledge API", description="API for visualizing knowledge graphs stored in Dgraph", version="1.0.0"
)

app.add_exception_handler(GraphAPIException, graph_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(graph.router, prefix="/api/graph", tags=["graph"])
app.include_router(details.router, prefix="/api/details", tags=["details"])


@app.get("/")
async def root():
    return {"message": "Graph Knowledge API is running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Graph Knowledge API"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=7002)
