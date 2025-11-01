"""
Pytest configuration and fixtures for storage infrastructure tests.
"""

import pytest
import os
import tempfile
import shutil
from pathlib import Path


@pytest.fixture(scope="session")
def test_project_dir():
    """Get the test project directory."""
    return Path(__file__).parent.parent


@pytest.fixture(scope="session")
def terraform_dir(test_project_dir):
    """Get the Terraform directory."""
    return test_project_dir / "terraform"


@pytest.fixture
def temp_terraform_dir(terraform_dir):
    """Create a temporary copy of terraform directory for testing."""
    temp_dir = tempfile.mkdtemp(prefix="terraform_test_")
    
    try:
        # Copy terraform files to temp directory
        for tf_file in terraform_dir.glob("*.tf"):
            shutil.copy(tf_file, temp_dir)
        
        yield Path(temp_dir)
        
    finally:
        # Clean up
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_aws_credentials():
    """Mock AWS credentials for testing."""
    os.environ['AWS_ACCESS_KEY_ID'] = 'test-access-key'
    os.environ['AWS_SECRET_ACCESS_KEY'] = 'test-secret-key'
    os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
    
    yield
    
    # Clean up
    for key in ['AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_DEFAULT_REGION']:
        if key in os.environ:
            del os.environ[key]


@pytest.fixture
def sample_terraform_outputs():
    """Sample Terraform outputs for testing."""
    return {
        "artifacts_bucket_name": {
            "sensitive": False,
            "type": "string",
            "value": "test-project-artifacts-dev"
        },
        "artifacts_bucket_arn": {
            "sensitive": False,
            "type": "string", 
            "value": "arn:aws:s3:::test-project-artifacts-dev"
        },
        "logs_bucket_name": {
            "sensitive": False,
            "type": "string",
            "value": "test-project-logs-dev"
        },
        "logs_bucket_arn": {
            "sensitive": False,
            "type": "string",
            "value": "arn:aws:s3:::test-project-logs-dev"
        },
        "metrics_bucket_name": {
            "sensitive": False,
            "type": "string",
            "value": "test-project-metrics-dev"
        },
        "metrics_bucket_arn": {
            "sensitive": False,
            "type": "string",
            "value": "arn:aws:s3:::test-project-metrics-dev"
        },
        "state_bucket_name": {
            "sensitive": False,
            "type": "string",
            "value": "test-project-terraform-state-dev"
        },
        "state_lock_table_name": {
            "sensitive": False,
            "type": "string",
            "value": "test-project-terraform-state-lock-dev"
        },
        "iam_role_arn": {
            "sensitive": False,
            "type": "string",
            "value": "arn:aws:iam::123456789012:role/test-project-application-role-dev"
        }
    }