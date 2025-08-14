import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from main import app

client = TestClient(app)

class TestGraphAPI:
    
    @patch('app.database.get_db_client')
    def test_initial_graph_community_view(self, mock_db_client):
        mock_client = Mock()
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value.json = '{"communities": [{"id": "test_community", "title": "Test Community", "level": 1}]}'
        mock_db_client.return_value = mock_client
        
        response = client.get("/api/graph/initial?view_type=community")
        assert response.status_code == 200
        data = response.json()
        assert "nodes" in data
        assert "edges" in data

    @patch('app.database.get_db_client')
    def test_initial_graph_entity_view_missing_type(self, mock_db_client):
        response = client.get("/api/graph/initial?view_type=entity")
        assert response.status_code == 400

    @patch('app.database.get_db_client')
    def test_initial_graph_invalid_view_type(self, mock_db_client):
        response = client.get("/api/graph/initial?view_type=invalid")
        assert response.status_code == 422

    @patch('app.database.get_db_client')
    def test_get_children_not_found(self, mock_db_client):
        mock_client = Mock()
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value.json = '{"node": []}'
        mock_db_client.return_value = mock_client
        
        response = client.get("/api/graph/children/nonexistent")
        assert response.status_code == 404

    @patch('app.database.get_db_client')
    def test_get_related_entities(self, mock_db_client):
        mock_client = Mock()
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value.json = '{"entity": [{"related_entities": [{"id": "related1", "title": "Related Entity", "type": "Entity"}]}]}'
        mock_db_client.return_value = mock_client
        
        response = client.get("/api/graph/related/test_entity")
        assert response.status_code == 200
        data = response.json()
        assert "nodes" in data
        assert "edges" in data