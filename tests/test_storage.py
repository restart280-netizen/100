import pytest
import numpy as np
import tempfile
import shutil
from unittest.mock import Mock, MagicMock, patch
from src.recommender import S3ModelStorage, ModelState


@pytest.fixture
def mock_s3_client():
    with patch('boto3.client') as mock_client:
        client = MagicMock()
        mock_client.return_value = client
        
        client.head_bucket.return_value = True
        client.put_object.return_value = {'ETag': 'mock-etag'}
        
        yield client


@pytest.fixture
def storage(mock_s3_client):
    return S3ModelStorage(
        bucket_name='test-bucket',
        prefix='test-models/'
    )


@pytest.fixture
def sample_model_state():
    return ModelState(
        version='v1.0.0',
        user_factors=np.random.randn(10, 20).astype(np.float32),
        item_factors=np.random.randn(15, 20).astype(np.float32),
        user_id_map={'user_1': 0, 'user_2': 1},
        item_id_map={'item_1': 0, 'item_2': 1},
        embeddings={'item_1': np.random.randn(50).astype(np.float32)},
        interaction_count=100
    )


def test_save_model(storage, sample_model_state, mock_s3_client):
    version = storage.save_model(sample_model_state)
    
    assert version == 'v1.0.0'
    assert mock_s3_client.put_object.call_count >= 2


def test_model_state_serialization(sample_model_state):
    import pickle
    import io
    
    buffer = io.BytesIO()
    pickle.dump(sample_model_state, buffer)
    buffer.seek(0)
    
    loaded_state = pickle.load(buffer)
    
    assert loaded_state.version == sample_model_state.version
    assert loaded_state.interaction_count == sample_model_state.interaction_count
    assert np.array_equal(loaded_state.user_factors, sample_model_state.user_factors)


def test_load_model_not_found(storage, mock_s3_client):
    from botocore.exceptions import ClientError
    
    error_response = {'Error': {'Code': 'NoSuchKey'}}
    mock_s3_client.get_object.side_effect = ClientError(error_response, 'GetObject')
    
    result = storage.load_model('nonexistent')
    assert result is None


def test_list_versions_empty(storage, mock_s3_client):
    mock_s3_client.get_paginator.return_value.paginate.return_value = []
    
    versions = storage.list_versions()
    assert versions == []
