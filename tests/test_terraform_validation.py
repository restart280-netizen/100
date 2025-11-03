"""
Tests for Terraform configuration validation.
"""

import pytest
import subprocess
import os
import tempfile
import json
from pathlib import Path


class TestTerraformValidation:
    """Test Terraform configuration validation."""
    
    @pytest.fixture
    def terraform_dir(self):
        """Get the Terraform directory path."""
        return Path(__file__).parent.parent / "terraform"
    
    def test_terraform_files_exist(self, terraform_dir):
        """Test that all required Terraform files exist."""
        required_files = [
            "main.tf",
            "variables.tf", 
            "outputs.tf",
            "s3_buckets.tf",
            "iam.tf"
        ]
        
        for file_name in required_files:
            file_path = terraform_dir / file_name
            assert file_path.exists(), f"Required Terraform file {file_name} does not exist"
            assert file_path.is_file(), f"{file_name} is not a file"
    
    def test_terraform_validate(self, terraform_dir):
        """Test that Terraform configuration validates successfully."""
        # Change to terraform directory
        original_cwd = os.getcwd()
        try:
            os.chdir(terraform_dir)
            
            # Run terraform validate
            result = subprocess.run(
                ["terraform", "validate"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # Assert validation passes
            assert result.returncode == 0, f"Terraform validation failed: {result.stderr}"
            
        except subprocess.TimeoutExpired:
            pytest.fail("Terraform validation timed out")
        finally:
            os.chdir(original_cwd)
    
    def test_terraform_format_check(self, terraform_dir):
        """Test that Terraform configuration is properly formatted."""
        # Change to terraform directory
        original_cwd = os.getcwd()
        try:
            os.chdir(terraform_dir)
            
            # Run terraform fmt -check
            result = subprocess.run(
                ["terraform", "fmt", "-check", "-diff"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # Assert formatting is correct
            assert result.returncode == 0, f"Terraform formatting check failed: {result.stderr}"
            
        except subprocess.TimeoutExpired:
            pytest.fail("Terraform format check timed out")
        finally:
            os.chdir(original_cwd)
    
    def test_terraform_plan_dry_run(self, terraform_dir):
        """Test that Terraform plan can be executed successfully."""
        # Change to terraform directory
        original_cwd = os.getcwd()
        try:
            os.chdir(terraform_dir)
            
            # Create a temporary backend config to avoid state issues
            with tempfile.NamedTemporaryFile(mode='w', suffix='.tf', delete=False) as f:
                f.write("""
# Temporary backend config for testing
terraform {
  backend "local" {}
}
""")
                temp_backend_file = f.name
            
            try:
                # Run terraform init
                init_result = subprocess.run(
                    ["terraform", "init"],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                assert init_result.returncode == 0, f"Terraform init failed: {init_result.stderr}"
                
                # Run terraform plan (dry run)
                plan_result = subprocess.run(
                    ["terraform", "plan"],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                # Plan should succeed (even if it shows changes)
                assert plan_result.returncode == 0, f"Terraform plan failed: {plan_result.stderr}"
                
                # Check that plan output contains expected resources
                plan_output = plan_result.stdout
                expected_resources = [
                    "aws_s3_bucket",
                    "aws_iam_role",
                    "aws_iam_policy"
                ]
                
                for resource in expected_resources:
                    assert resource in plan_output, f"Expected resource {resource} not found in plan output"
                    
            finally:
                # Clean up temporary file
                os.unlink(temp_backend_file)
                
        except subprocess.TimeoutExpired:
            pytest.fail("Terraform plan timed out")
        finally:
            os.chdir(original_cwd)
    
    def test_variable_definitions(self, terraform_dir):
        """Test that all variables are properly defined."""
        variables_file = terraform_dir / "variables.tf"
        
        with open(variables_file, 'r') as f:
            content = f.read()
        
        # Check for required variables
        required_variables = [
            "aws_region",
            "environment", 
            "project_name",
            "artifacts_bucket_retention_days",
            "logs_bucket_retention_days",
            "metrics_bucket_retention_days"
        ]
        
        for var in required_variables:
            assert f'variable "{var}"' in content, f"Required variable {var} not defined"
    
    def test_output_definitions(self, terraform_dir):
        """Test that all outputs are properly defined."""
        outputs_file = terraform_dir / "outputs.tf"
        
        with open(outputs_file, 'r') as f:
            content = f.read()
        
        # Check for required outputs
        required_outputs = [
            "artifacts_bucket_name",
            "artifacts_bucket_arn",
            "logs_bucket_name", 
            "logs_bucket_arn",
            "metrics_bucket_name",
            "metrics_bucket_arn",
            "state_bucket_name",
            "state_lock_table_name",
            "iam_role_arn"
        ]
        
        for output in required_outputs:
            assert f'output "{output}"' in content, f"Required output {output} not defined"
    
    def test_security_configurations(self, terraform_dir):
        """Test that security configurations are properly implemented."""
        s3_buckets_file = terraform_dir / "s3_buckets.tf"
        
        with open(s3_buckets_file, 'r') as f:
            content = f.read()
        
        # Check for security configurations
        security_configs = [
            "aws_s3_bucket_public_access_block",
            "aws_s3_bucket_server_side_encryption_configuration",
            "aws_s3_bucket_versioning"
        ]
        
        for config in security_configs:
            assert config in content, f"Security configuration {config} not found"
    
    def test_iam_least_privilege(self, terraform_dir):
        """Test that IAM policies follow least privilege principle."""
        iam_file = terraform_dir / "iam.tf"
        
        with open(iam_file, 'r') as f:
            content = f.read()
        
        # Check for specific, limited permissions
        allowed_actions = [
            "s3:GetObject",
            "s3:PutObject", 
            "s3:DeleteObject",
            "s3:ListBucket"
        ]
        
        # Ensure no overly permissive actions like "*"
        assert "s3:*" not in content, "Found overly permissive S3 action"
        # Check for wildcard permissions in Action blocks
        action_blocks = content.split('"Action"')
        for i, block in enumerate(action_blocks[1:], 1):  # Skip first split
            if '*' in block and 'Effect' in block:
                # This is likely an Action block with wildcard
                assert False, f"Found wildcard permissions in Action block {i}"
        
        # Check that allowed actions are present
        for action in allowed_actions:
            assert action in content, f"Expected action {action} not found in IAM policies"
    
    def test_lifecycle_configurations(self, terraform_dir):
        """Test that lifecycle configurations are properly implemented."""
        s3_buckets_file = terraform_dir / "s3_buckets.tf"
        
        with open(s3_buckets_file, 'r') as f:
            content = f.read()
        
        # Check for lifecycle configurations
        lifecycle_configs = [
            "aws_s3_bucket_lifecycle_configuration",
            "expiration",
            "noncurrent_version_expiration"
        ]
        
        for config in lifecycle_configs:
            assert config in content, f"Lifecycle configuration {config} not found"
    
    def test_backend_configuration(self, terraform_dir):
        """Test that Terraform backend is properly configured."""
        main_file = terraform_dir / "main.tf"
        
        with open(main_file, 'r') as f:
            content = f.read()
        
        # Check for backend configuration (commented or uncommented)
        assert 'backend "s3"' in content, "S3 backend not configured"
        
        # Check for backend security features in commented section
        backend_features = [
            "encrypt = true",
            "use_lockfile = true"
        ]
        
        for feature in backend_features:
            assert feature in content, f"Backend feature {feature} not configured"


class TestTerraformCompliance:
    """Test Terraform compliance with security best practices."""
    
    @pytest.fixture
    def terraform_dir(self):
        """Get the Terraform directory path."""
        return Path(__file__).parent.parent / "terraform"
    
    def test_no_hardcoded_secrets(self, terraform_dir):
        """Test that no secrets are hardcoded in Terraform files."""
        secret_patterns = [
            "password",
            "secret_key",
            "access_key",
            "private_key"
        ]
        
        for tf_file in terraform_dir.glob("*.tf"):
            with open(tf_file, 'r') as f:
                content = f.read()
            
            for pattern in secret_patterns:
                # Check for pattern in quotes (potential hardcoded values)
                assert f'"{pattern}"' not in content.lower(), f"Potential hardcoded secret found in {tf_file.name}"
    
    def test_resource_naming_conventions(self, terraform_dir):
        """Test that resources follow consistent naming conventions."""
        s3_buckets_file = terraform_dir / "s3_buckets.tf"
        
        with open(s3_buckets_file, 'r') as f:
            content = f.read()
        
        # Check that bucket names use variables for environment and project
        assert 'var.project_name' in content, "Bucket names should use project_name variable"
        assert 'var.environment' in content, "Bucket names should use environment variable"
    
    def test_required_providers(self, terraform_dir):
        """Test that required providers are properly specified."""
        main_file = terraform_dir / "main.tf"
        
        with open(main_file, 'r') as f:
            content = f.read()
        
        # Check for required providers block
        assert 'required_providers' in content, "Required providers not specified"
        assert 'aws' in content, "AWS provider not specified"
        assert 'version' in content, "Provider version not specified"