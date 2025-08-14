# Graph Knowledge API

A FastAPI-based backend service for visualizing knowledge graphs stored in Dgraph.

## Features

- **Initialize Views**: Get initial graph data for community or entity views
- **Node Details**: Retrieve detailed information about specific nodes
- **Graph Expansion**: Get children nodes and related entities
- **Error Handling**: Comprehensive error handling and logging

## API Endpoints

### Graph Operations
- `GET /api/graph/initial?view_type=community` - Get all top-level communities
- `GET /api/graph/initial?view_type=entity&entity_type=Book` - Get entities by type with children
- `GET /api/graph/children/{node_id}` - Get child nodes of a specific node
- `GET /api/graph/related/{entity_id}` - Get related entities

### Node Details
- `GET /api/details/{node_id}` - Get detailed information about a node

### Health Check
- `GET /health` - Service health check

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your Dgraph connection details
```

3. Run the service:
```bash
python run.py
```

4. Access API documentation:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Testing

Run tests with:
```bash
pytest
```

## Configuration

The service uses the following environment variables:
- `DGRAPH_HOST`: Dgraph gRPC endpoint (default: localhost:9080)
- `DGRAPH_HTTP_HOST`: Dgraph HTTP endpoint (default: localhost:8087)

## Development

The project structure:
```
app/
├── routers/
│   ├── graph.py       # Graph-related endpoints
│   └── details.py     # Node details endpoints
├── config.py          # Configuration settings
├── database.py        # Database connection
├── models.py          # Pydantic models
├── exceptions.py      # Custom exceptions
└── logging_config.py  # Logging configuration
```