from typing import Optional, Any
from app.config import settings
import logging

logger = logging.getLogger(__name__)

try:
    import pydgraph
    PYDGRAPH_AVAILABLE = True
except ImportError:
    PYDGRAPH_AVAILABLE = False
    logger.warning("pydgraph not available, using mock client")
    
    class MockDgraphClient:
        def txn(self, read_only=True):
            return MockTransaction()
        
        def close(self):
            pass
    
    class MockTransaction:
        def query(self, query_string):
            return MockQueryResult()
        
        def discard(self):
            pass
    
    class MockQueryResult:
        def __init__(self):
            self.json = '{"communities": [], "entities": [], "node": [], "relationships": [], "reports": []}'

class DGraphClient:
    def __init__(self):
        self._client: Optional[Any] = None
    
    def connect(self):
        if self._client is None:
            if PYDGRAPH_AVAILABLE:
                try:
                    stub = pydgraph.DgraphClientStub(settings.dgraph_host)
                    self._client = pydgraph.DgraphClient(stub)
                    logger.info(f"Connected to DGraph at {settings.dgraph_host}")
                except Exception as e:
                    logger.error(f"Failed to connect to DGraph: {e}")
                    logger.warning("Using mock client instead")
                    self._client = MockDgraphClient()
            else:
                logger.warning("Using mock DGraph client")
                self._client = MockDgraphClient()
        return self._client
    
    def close(self):
        if self._client:
            self._client.close()
            self._client = None

db_client = DGraphClient()

def get_db_client():
    return db_client.connect()