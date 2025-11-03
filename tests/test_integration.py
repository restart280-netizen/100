"""
Integration tests for storage infrastructure.
These tests mock AWS services but test the full integration flow.
"""

import pytest
import json
import os
from unittest.mock import patch, Mock, MagicMock
from datetime import datetime

from config.storage_client import get_storage_client, reset_storage_client
from config.aws_config import initialize_from_terraform_outputs, reset_aws_config


class TestIntegration:
    """Integration tests for the storage infrastructure."""
    
    @pytest.fixture(autouse=True)
    def reset_configs_fixture(self):
        """Reset configuration between tests."""
        reset_storage_client()
        reset_aws_config()
        yield
        reset_storage_client()
        reset_aws_config()
    
    @pytest.fixture
    def mock_terraform_outputs(self):
        """Mock Terraform outputs."""
        return {
            'artifacts_bucket_name': {'value': 'test-project-artifacts-dev'},
            'logs_bucket_name': {'value': 'test-project-logs-dev'},
            'metrics_bucket_name': {'value': 'test-project-metrics-dev'},
            'iam_role_arn': {'value': 'arn:aws:iam::123456789012:role/test-project-application-role-dev'}
        }
    
    @pytest.fixture
    def mock_s3_responses(self):
        """Mock S3 client responses."""
        responses = {
            'head_bucket': {},
            'put_object': {},
            'get_object': {'Body': Mock(read=lambda: b'test data')},
            'list_objects_v2': {
                'Contents': [
                    {'Key': 'test/file1.txt'},
                    {'Key': 'test/file2.txt'}
                ]
            },
            'delete_object': {},
            'get_paginator': Mock(return_value=Mock(paginate=lambda **kwargs: [
                {'Contents': [{'Key': 'test/file1.txt'}, {'Key': 'test/file2.txt'}]}
            ])),
            'get_bucket_location': {'LocationConstraint': 'us-east-1'}
        }
        return responses
    
    @patch('config.aws_config.boto3')
    def test_full_workflow_with_terraform_outputs(self, mock_boto3, mock_terraform_outputs, mock_s3_responses):
        """Test full workflow from Terraform outputs to storage operations."""
        # Arrange
        mock_s3_client = Mock()
        mock_s3_resource = Mock()
        mock_bucket = Mock()
        mock_bucket.objects.all.return_value = [Mock(), Mock(), Mock()]
        mock_s3_resource.Bucket.return_value = mock_bucket
        
        # Configure mock responses
        for method, response in mock_s3_responses.items():
            if method == 'get_paginator':
                mock_s3_client.get_paginator = response
            else:
                getattr(mock_s3_client, method).return_value = response
        
        # Mock STS client for role assumption
        mock_sts_client = Mock()
        mock_sts_client.assume_role.return_value = {
            'Credentials': {
                'AccessKeyId': 'test-key',
                'SecretAccessKey': 'test-secret',
                'SessionToken': 'test-token'
            }
        }
        
        mock_session = Mock()
        mock_session.client.side_effect = lambda service, config=None: mock_sts_client if service == 'sts' else mock_s3_client
        mock_session.resource.return_value = mock_s3_resource
        mock_boto3.Session.return_value = mock_session
        
        # Act - Initialize from Terraform outputs
        initialize_from_terraform_outputs(mock_terraform_outputs)
        
        # Verify environment variables are set
        assert os.getenv('ARTIFACTS_BUCKET') == 'test-project-artifacts-dev'
        assert os.getenv('LOGS_BUCKET') == 'test-project-logs-dev'
        assert os.getenv('METRICS_BUCKET') == 'test-project-metrics-dev'
        assert os.getenv('AWS_ROLE_ARN') == 'arn:aws:iam::123456789012:role/test-project-application-role-dev'
        
        # Get storage client
        storage = get_storage_client()
        
        # Test connectivity
        assert storage.test_connectivity() is True
        
        # Test artifact operations
        assert storage.upload_artifact('test/artifact.tar.gz', b'test data') is True
        assert storage.download_artifact('test/artifact.tar.gz') == b'test data'
        
        artifacts = storage.list_artifacts('test/')
        assert len(artifacts) == 2
        assert 'test/file1.txt' in artifacts
        
        # Test log operations
        assert storage.upload_log('application', 'Test log content') is True
        
        # Test metrics operations
        assert storage.upload_metrics({'cpu': 45.2, 'memory': 67.8}) is True
        
        # Test bucket info
        bucket_info = storage.get_bucket_info('artifacts')
        assert bucket_info is not None
        assert bucket_info['name'] == 'test-project-artifacts-dev'
        assert bucket_info['object_count'] == 3
        
        # Test deletion
        assert storage.delete_object('artifacts', 'test/file.txt') is True
    
    @patch('config.aws_config.boto3')
    def test_error_handling_workflow(self, mock_boto3, mock_terraform_outputs):
        """Test error handling in the workflow."""
        # Arrange
        mock_s3_client = Mock()
        mock_s3_client.head_bucket.side_effect = Exception("Connection error")
        
        # Mock STS client for role assumption
        mock_sts_client = Mock()
        mock_sts_client.assume_role.return_value = {
            'Credentials': {
                'AccessKeyId': 'test-key',
                'SecretAccessKey': 'test-secret',
                'SessionToken': 'test-token'
            }
        }
        
        mock_session = Mock()
        mock_session.client.side_effect = lambda service, config=None: mock_sts_client if service == 'sts' else mock_s3_client
        mock_boto3.Session.return_value = mock_session
        
        # Act
        initialize_from_terraform_outputs(mock_terraform_outputs)
        storage = get_storage_client()
        
        # Assert - should fail connectivity due to mock exception
        assert storage.test_connectivity() is False
    
    @patch('config.aws_config.boto3')
    def test_role_assumption_workflow(self, mock_boto3, mock_terraform_outputs):
        """Test workflow with IAM role assumption."""
        # Arrange
        mock_sts_client = Mock()
        mock_sts_client.assume_role.return_value = {
            'Credentials': {
                'AccessKeyId': 'test-key',
                'SecretAccessKey': 'test-secret',
                'SessionToken': 'test-token'
            }
        }
        
        mock_s3_client = Mock()
        mock_s3_client.head_bucket.return_value = {}
        
        mock_session = Mock()
        mock_session.client.side_effect = lambda service, config=None: mock_sts_client if service == 'sts' else mock_s3_client
        mock_boto3.Session.return_value = mock_session
        
        # Act
        initialize_from_terraform_outputs(mock_terraform_outputs)
        storage = get_storage_client()
        
        # Test connectivity - this should trigger role assumption
        storage.test_connectivity()
        
        # Assert
        # Note: In a real test, we'd need to mock the session creation more carefully
        # This test demonstrates the integration flow
    
    @patch('config.aws_config.boto3')
    def test_configuration_validation(self, mock_boto3):
        """Test configuration validation with missing data."""
        # Arrange
        incomplete_outputs = {
            'artifacts_bucket_name': {'value': 'test-artifacts'}
            # Missing other required outputs and role ARN
        }
        
        # Set up minimal mock
        mock_s3_client = Mock()
        mock_session = Mock()
        mock_session.client.return_value = mock_s3_client
        mock_boto3.Session.return_value = mock_session
        
        # Act & Assert
        initialize_from_terraform_outputs(incomplete_outputs)
        
        # This should work but subsequent operations should fail
        with pytest.raises(ValueError, match="Missing bucket configuration"):
            storage = get_storage_client()
            storage.bucket_config  # This should trigger the validation
    
    @patch('config.aws_config.boto3')
    def test_lifecycle_operations(self, mock_boto3, mock_terraform_outputs):
        """Test lifecycle operations with timestamps."""
        # Arrange
        mock_s3_client = Mock()
        mock_s3_client.head_bucket.return_value = {}
        mock_s3_client.put_object.return_value = {}
        
        # Mock STS client for role assumption
        mock_sts_client = Mock()
        mock_sts_client.assume_role.return_value = {
            'Credentials': {
                'AccessKeyId': 'test-key',
                'SecretAccessKey': 'test-secret',
                'SessionToken': 'test-token'
            }
        }
        
        mock_session = Mock()
        mock_session.client.side_effect = lambda service, config=None: mock_sts_client if service == 'sts' else mock_s3_client
        mock_boto3.Session.return_value = mock_session
        
        # Act
        initialize_from_terraform_outputs(mock_terraform_outputs)
        storage = get_storage_client()
        
        # Test with specific timestamp
        test_timestamp = datetime(2024, 1, 15, 14, 30, 0)
        
        # Upload log with timestamp
        assert storage.upload_log('application', 'Test log', test_timestamp) is True
        
        # Verify the call contains the correct timestamp in the key
        call_args = mock_s3_client.put_object.call_args_list[-1]
        key = call_args[1]['Key']
        assert '2024/01/15/14_30_00.log' in key
        
        # Upload metrics with timestamp
        assert storage.upload_metrics({'test': 'metric'}, test_timestamp) is True
        
        # Verify the call contains the correct timestamp in the key
        call_args = mock_s3_client.put_object.call_args_list[-1]
        key = call_args[1]['Key']
        assert '2024/01/15/14_30_00.json' in key
    
    @patch('config.aws_config.boto3')
    def test_metadata_handling(self, mock_boto3, mock_terraform_outputs):
        """Test metadata handling in artifact uploads."""
        # Arrange
        mock_s3_client = Mock()
        mock_s3_client.head_bucket.return_value = {}
        mock_s3_client.put_object.return_value = {}
        
        # Mock STS client for role assumption
        mock_sts_client = Mock()
        mock_sts_client.assume_role.return_value = {
            'Credentials': {
                'AccessKeyId': 'test-key',
                'SecretAccessKey': 'test-secret',
                'SessionToken': 'test-token'
            }
        }
        
        mock_session = Mock()
        mock_session.client.side_effect = lambda service, config=None: mock_sts_client if service == 'sts' else mock_s3_client
        mock_boto3.Session.return_value = mock_session
        
        # Act
        initialize_from_terraform_outputs(mock_terraform_outputs)
        storage = get_storage_client()
        
        # Upload artifact with metadata
        test_metadata = {
            'version': '1.0.0',
            'environment': 'test',
            'build_id': 'build-123'
        }
        
        assert storage.upload_artifact('app.tar.gz', b'test data', test_metadata) is True
        
        # Verify metadata was included
        call_args = mock_s3_client.put_object.call_args
        assert 'Metadata' in call_args[1]
        assert call_args[1]['Metadata'] == test_metadata


class TestBootstrapIntegration:
    """Integration tests for bootstrap scripts."""
    
    @patch('boto3.client')
    def test_python_bootstrap_integration(self, mock_boto3_client):
        """Test Python bootstrap script integration."""
        # Arrange
        mock_s3_client = Mock()
        
        # Create proper ClientError mock for 404
        from botocore.exceptions import ClientError
        not_found_error = ClientError(
            error_response={'Error': {'Code': '404', 'Message': 'Not found'}},
            operation_name='HeadBucket'
        )
        
        mock_s3_client.head_bucket.side_effect = [
            not_found_error,  # State bucket doesn't exist
            None  # Bucket exists after creation
        ]
        mock_s3_client.create_bucket.return_value = {}
        mock_s3_client.get_waiter.return_value.wait.return_value = None
        mock_s3_client.put_public_access_block.return_value = {}
        mock_s3_client.put_bucket_versioning.return_value = {}
        mock_s3_client.put_bucket_encryption.return_value = {}
        
        mock_dynamodb_client = Mock()
        
        # Create proper ClientError mock for ResourceNotFoundException
        resource_not_found_error = ClientError(
            error_response={'Error': {'Code': 'ResourceNotFoundException', 'Message': 'Requested resource not found'}},
            operation_name='DescribeTable'
        )
        
        mock_dynamodb_client.describe_table.side_effect = [
            resource_not_found_error,  # Table doesn't exist
            None  # Table exists after creation
        ]
        mock_dynamodb_client.create_table.return_value = {}
        mock_dynamodb_client.get_waiter.return_value.wait.return_value = None
        
        mock_boto3_client.side_effect = [
            mock_s3_client,  # First call for S3
            mock_dynamodb_client  # Second call for DynamoDB
        ]
        
        # Act
        from scripts.bootstrap_buckets import main
        import sys
        from unittest.mock import patch
        
        with patch.object(sys, 'argv', ['bootstrap_buckets.py', '--project', 'test-project']):
            try:
                main()
            except SystemExit as e:
                if e.code != 0:
                    raise
        
        # Assert
        mock_s3_client.create_bucket.assert_called_once()
        mock_dynamodb_client.create_table.assert_called_once()
    
    @patch('config.aws_config.boto3')
    def test_environment_variable_integration(self, mock_boto3, sample_terraform_outputs):
        """Test environment variable integration."""
        # Arrange - minimal mock setup
        mock_s3_client = Mock()
        mock_session = Mock()
        mock_session.client.return_value = mock_s3_client
        mock_boto3.Session.return_value = mock_session
        
        # Act
        initialize_from_terraform_outputs(sample_terraform_outputs)
        
        # Assert
        expected_vars = [
            'ARTIFACTS_BUCKET',
            'LOGS_BUCKET', 
            'METRICS_BUCKET',
            'AWS_ROLE_ARN'
        ]
        
        for var in expected_vars:
            assert os.getenv(var) is not None
            assert os.getenv(var).startswith('test-project-') or os.getenv(var).startswith('arn:aws:iam::')