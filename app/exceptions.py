from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)

class GraphAPIException(Exception):
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class DatabaseConnectionError(GraphAPIException):
    def __init__(self, message: str = "Database connection failed"):
        super().__init__(message, 503)

class NodeNotFoundError(GraphAPIException):
    def __init__(self, node_id: str):
        super().__init__(f"Node with id '{node_id}' not found", 404)

class InvalidQueryError(GraphAPIException):
    def __init__(self, message: str = "Invalid query parameters"):
        super().__init__(message, 400)

async def graph_exception_handler(request: Request, exc: GraphAPIException):
    logger.error(f"GraphAPI Exception: {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "type": type(exc).__name__}
    )

async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "type": "InternalServerError"}
    )