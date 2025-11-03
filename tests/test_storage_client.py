"""
Tests for the storage client functionality.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from config.storage_client import StorageClient
from config.aws_config import AWSConfig


class TestStorageClient:
    """Test cases for StorageClient class."""
    
    @pytest.fixture
    def mock_aws_config(self):
        """Mock AWS configuration."""
        config = Mock(spec=AWSConfig)
        config.get_bucket_config.return_value = {
            'artifacts': 'test-artifacts-bucket',
            'logs': 'test-logs-bucket',
            'metrics': 'test-metrics-bucket'
        }
        return config
    
    @pytest.fixture
    def mock_s3_client(self):
        """Mock S3 client."""
        client = Mock()
        return client
    
    @pytest.fixture
    def mock_s3_resource(self):
        """Mock S3 resource."""
        resource = Mock()
        return resource
    
    @pytest.fixture
    def storage_client(self, mock_aws_config, mock_s3_client, mock_s3_resource):
        """Create storage client with mocked dependencies."""
        with patch('config.storage_client.get_aws_config', return_value=mock_aws_config):
            with patch.object(mock_aws_config, 'get_s3_client', return_value=mock_s3_client):
                with patch.object(mock_aws_config, 'get_s3_resource', return_value=mock_s3_resource):
                    return StorageClient()
    
    def test_upload_artifact_success(self, storage_client, mock_s3_client):
        """Test successful artifact upload."""
        # Arrange
        test_data = b"test artifact data"
        test_key = "test/artifact.tar.gz"
        test_metadata = {"version": "1.0", "env": "test"}
        
        # Act
        result = storage_client.upload_artifact(test_key, test_data, test_metadata)
        
        # Assert
        assert result is True
        mock_s3_client.put_object.assert_called_once_with(
            Bucket='test-artifacts-bucket',
            Key=test_key,
            Body=test_data,
            Metadata=test_metadata
        )
    
    def test_upload_artifact_failure(self, storage_client, mock_s3_client):
        """Test artifact upload failure."""
        # Arrange
        mock_s3_client.put_object.side_effect = Exception("S3 error")
        
        # Act
        result = storage_client.upload_artifact("test/key", b"data")
        
        # Assert
        assert result is False
    
    def test_download_artifact_success(self, storage_client, mock_s3_client):
        """Test successful artifact download."""
        # Arrange
        test_data = b"test artifact data"
        test_key = "test/artifact.tar.gz"
        mock_response = {'Body': Mock()}
        mock_response['Body'].read.return_value = test_data
        mock_s3_client.get_object.return_value = mock_response
        
        # Act
        result = storage_client.download_artifact(test_key)
        
        # Assert
        assert result == test_data
        mock_s3_client.get_object.assert_called_once_with(
            Bucket='test-artifacts-bucket',
            Key=test_key
        )
    
    def test_download_artifact_failure(self, storage_client, mock_s3_client):
        """Test artifact download failure."""
        # Arrange
        mock_s3_client.get_object.side_effect = Exception("S3 error")
        
        # Act
        result = storage_client.download_artifact("test/key")
        
        # Assert
        assert result is None
    
    def test_list_artifacts_success(self, storage_client, mock_s3_client):
        """Test successful artifacts listing."""
        # Arrange
        mock_paginator = Mock()
        mock_page_iterator = [
            {'Contents': [{'Key': 'test1.txt'}, {'Key': 'test2.txt'}]},
            {'Contents': [{'Key': 'test3.txt'}]}
        ]
        mock_paginator.paginate.return_value = mock_page_iterator
        mock_s3_client.get_paginator.return_value = mock_paginator
        
        # Act
        result = storage_client.list_artifacts("test/")
        
        # Assert
        assert result == ['test1.txt', 'test2.txt', 'test3.txt']
        mock_s3_client.get_paginator.assert_called_once_with('list_objects_v2')
    
    def test_upload_log_success(self, storage_client, mock_s3_client):
        """Test successful log upload."""
        # Arrange
        test_content = "Application log content"
        test_log_type = "application"
        test_timestamp = datetime(2024, 1, 1, 12, 0, 0)
        
        # Act
        result = storage_client.upload_log(test_log_type, test_content, test_timestamp)
        
        # Assert
        assert result is True
        mock_s3_client.put_object.assert_called_once()
        call_args = mock_s3_client.put_object.call_args
        assert call_args[1]['Bucket'] == 'test-logs-bucket'
        assert call_args[1]['ContentType'] == 'text/plain'
        assert 'logs/application/2024/01/01/12_00_00.log' in call_args[1]['Key']
    
    def test_upload_metrics_success(self, storage_client, mock_s3_client):
        """Test successful metrics upload."""
        # Arrange
        test_metrics = {"cpu": 45.2, "memory": 67.8}
        test_timestamp = datetime(2024, 1, 1, 12, 0, 0)
        
        # Act
        result = storage_client.upload_metrics(test_metrics, test_timestamp)
        
        # Assert
        assert result is True
        mock_s3_client.put_object.assert_called_once()
        call_args = mock_s3_client.put_object.call_args
        assert call_args[1]['Bucket'] == 'test-metrics-bucket'
        assert call_args[1]['ContentType'] == 'application/json'
        assert 'metrics/2024/01/01/12_00_00.json' in call_args[1]['Key']
    
    def test_delete_object_success(self, storage_client, mock_s3_client):
        """Test successful object deletion."""
        # Act
        result = storage_client.delete_object('artifacts', 'test/key.txt')
        
        # Assert
        assert result is True
        mock_s3_client.delete_object.assert_called_once_with(
            Bucket='test-artifacts-bucket',
            Key='test/key.txt'
        )
    
    def test_delete_object_invalid_bucket(self, storage_client):
        """Test object deletion with invalid bucket type."""
        # Act
        result = storage_client.delete_object('invalid', 'test/key.txt')
        
        # Assert
        assert result is False
    
    def test_get_bucket_info_success(self, storage_client, mock_s3_client, mock_s3_resource):
        """Test successful bucket info retrieval."""
        # Arrange
        mock_bucket = Mock()
        mock_bucket.objects.all.return_value = [Mock(), Mock(), Mock()]  # 3 objects
        mock_s3_resource.Bucket.return_value = mock_bucket
        mock_s3_client.get_bucket_location.return_value = {'LocationConstraint': 'us-east-1'}
        
        # Act
        result = storage_client.get_bucket_info('artifacts')
        
        # Assert
        assert result is not None
        assert result['name'] == 'test-artifacts-bucket'
        assert result['region'] == 'us-east-1'
        assert result['object_count'] == 3
    
    def test_get_bucket_info_invalid_bucket(self, storage_client):
        """Test bucket info retrieval with invalid bucket type."""
        # Act
        result = storage_client.get_bucket_info('invalid')
        
        # Assert
        assert result is None
    
    def test_test_connectivity_success(self, storage_client, mock_s3_client):
        """Test successful connectivity test."""
        # Arrange
        mock_s3_client.head_bucket.return_value = {}
        
        # Act
        result = storage_client.test_connectivity()
        
        # Assert
        assert result is True
        assert mock_s3_client.head_bucket.call_count == 3  # Called for each bucket
    
    def test_test_connectivity_failure(self, storage_client, mock_s3_client):
        """Test connectivity test with failure."""
        # Arrange
        mock_s3_client.head_bucket.side_effect = Exception("Connection error")
        
        # Act
        result = storage_client.test_connectivity()
        
        # Assert
        assert result is False


class TestAWSConfig:
    """Test cases for AWSConfig class."""
    
    def test_get_bucket_config_success(self):
        """Test successful bucket configuration retrieval."""
        # Arrange
        with patch.dict('os.environ', {
            'ARTIFACTS_BUCKET': 'test-artifacts',
            'LOGS_BUCKET': 'test-logs',
            'METRICS_BUCKET': 'test-metrics'
        }):
            # Act
            config = AWSConfig()
            result = config.get_bucket_config()
            
            # Assert
            assert result['artifacts'] == 'test-artifacts'
            assert result['logs'] == 'test-logs'
            assert result['metrics'] == 'test-metrics'
    
    def test_get_bucket_config_missing_buckets(self):
        """Test bucket configuration with missing environment variables."""
        # Arrange
        with patch.dict('os.environ', {}, clear=True):
            config = AWSConfig()
            
            # Act & Assert
            with pytest.raises(ValueError, match="Missing bucket configuration"):
                config.get_bucket_config()
    
    @patch('boto3.Session')
    def test_get_session_without_role(self, mock_session):
        """Test getting session without role assumption."""
        # Arrange
        config = AWSConfig(role_arn=None)
        
        # Act
        result = config.get_session()
        
        # Assert
        mock_session.assert_called_once()
        assert result == mock_session.return_value
    
    @patch('boto3.Session')
    def test_get_session_with_role(self, mock_session):
        """Test getting session with role assumption."""
        # Arrange
        mock_sts_client = Mock()
        mock_sts_client.assume_role.return_value = {
            'Credentials': {
                'AccessKeyId': 'test-key',
                'SecretAccessKey': 'test-secret',
                'SessionToken': 'test-token'
            }
        }
        
        mock_session_instance = Mock()
        mock_session_instance.client.return_value = mock_sts_client
        mock_session.return_value = mock_session_instance
        
        config = AWSConfig(role_arn='arn:aws:iam::123456789012:role/test-role')
        
        # Act
        result = config.get_session()
        
        # Assert
        mock_sts_client.assume_role.assert_called_once_with(
            RoleArn='arn:aws:iam::123456789012:role/test-role',
            RoleSessionName='application-session'
        )
        assert result is not None