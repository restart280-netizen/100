import pytest
import numpy as np
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from src.api.app import app, recommender
from src.recommender import HybridRecommender, Template, FeedbackInteraction


@pytest.fixture
def mock_recommender():
    rec = Mock(spec=HybridRecommender)
    rec.embedding_recommender = Mock()
    rec.mf_recommender = Mock()
    rec.mf_recommender.is_trained = True
    rec.mf_recommender.user_id_map = {'user_1': 0, 'user_2': 1}
    rec.mf_recommender.item_id_map = {'t1': 0, 't2': 1}
    rec.interaction_count = 50
    rec.version = 'v1.0.0'
    rec.embedding_weight = 0.5
    rec.mf_weight = 0.5
    rec.embedding_recommender.templates = {}
    return rec


@pytest.fixture
def client(mock_recommender):
    with patch('src.api.app.get_recommender', return_value=mock_recommender):
        with TestClient(app) as test_client:
            yield test_client


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "name" in response.json()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_add_templates(client, mock_recommender):
    templates = [
        {
            "template_id": "t1",
            "embedding": [0.1] * 50,
            "metadata": {"name": "Template 1"}
        }
    ]
    
    response = client.post("/templates", json=templates)
    assert response.status_code == 201
    assert response.json()["count"] == 1


def test_add_interactions(client, mock_recommender):
    interactions = [
        {
            "user_id": "user_1",
            "template_id": "t1",
            "score": 5.0
        }
    ]
    
    request_data = {
        "interactions": interactions,
        "incremental": False
    }
    
    response = client.post("/interactions", json=request_data)
    assert response.status_code == 200


def test_get_recommendations(client, mock_recommender):
    from src.recommender import RecommendationResult
    
    mock_result = RecommendationResult(
        template_id="t1",
        score=0.8,
        explanation={
            'mf_score': 0.6,
            'embedding_score': 0.7,
            'combined_score': 0.8,
            'mf_weight': 0.5,
            'embedding_weight': 0.5
        }
    )
    
    mock_recommender.get_recommendations.return_value = [mock_result]
    
    request_data = {
        "user_id": "user_1",
        "top_k": 5
    }
    
    response = client.post("/recommendations", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["template_id"] == "t1"


def test_get_recommendations_user_not_found(client, mock_recommender):
    mock_recommender.mf_recommender.user_id_map = {}
    
    request_data = {
        "user_id": "unknown_user",
        "top_k": 5
    }
    
    response = client.post("/recommendations", json=request_data)
    assert response.status_code == 404


def test_get_model_info(client, mock_recommender):
    response = client.get("/model/info")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data
    assert "interaction_count" in data
