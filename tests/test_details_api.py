import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from main import app

client = TestClient(app)

class TestDetailsAPI:
    
    @patch('app.database.get_db_client')
    def test_get_node_details_not_found(self, mock_db_client):
        mock_client = Mock()
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value.json = '{"node": []}'
        mock_db_client.return_value = mock_client
        
        response = client.get("/api/details/nonexistent")
        assert response.status_code == 404

    @patch('app.database.get_db_client')
    def test_get_entity_details(self, mock_db_client):
        mock_client = Mock()
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value.json = '{"node": [{"dgraph.type": ["Entity"], "id": "test_entity", "title": "Test Entity", "type": "KnowledgePoint", "description": "Test description", "frequency": 10, "degree": 5}]}'
        mock_db_client.return_value = mock_client
        
        response = client.get("/api/details/test_entity")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "test_entity"
        assert data["type"] == "Entity"
        assert "data" in data

    @patch('app.database.get_db_client')
    def test_get_community_details(self, mock_db_client):
        mock_client = Mock()
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        
        node_query_result = '{"node": [{"dgraph.type": ["Community"], "id": "test_community", "title": "Test Community", "level": 1}]}'
        report_query_result = '{"reports": [{"title": "Community Report", "summary": "Test summary", "findings": "Finding 1\\nFinding 2", "explanation": "Test explanation", "rating": 8}]}'
        
        mock_txn.query.side_effect = [
            Mock(json=node_query_result),
            Mock(json=report_query_result)
        ]
        mock_db_client.return_value = mock_client
        
        response = client.get("/api/details/test_community")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "test_community"
        assert data["type"] == "Community"
        assert "data" in data