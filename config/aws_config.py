"""
AWS configuration for application with boto3 settings.
This module provides configuration for accessing S3 buckets and other AWS resources.
"""

import os
import boto3
from typing import Optional, Dict, Any
from botocore.config import Config


class AWSConfig:
    """AWS configuration class for managing boto3 clients and resources."""
    
    def __init__(self, region: str = None, role_arn: str = None):
        """
        Initialize AWS configuration.
        
        Args:
            region: AWS region (defaults to AWS_REGION env var or us-east-1)
            role_arn: IAM role ARN to assume (optional)
        """
        self.region = region or os.getenv('AWS_REGION', 'us-east-1')
        self.role_arn = role_arn or os.getenv('AWS_ROLE_ARN')
        
        # Configure boto3 with retry settings
        self.boto_config = Config(
            region_name=self.region,
            retries={'max_attempts': 3, 'mode': 'adaptive'},
            max_pool_connections=50
        )
        
        # Bucket names from environment or defaults
        self.artifacts_bucket = os.getenv('ARTIFACTS_BUCKET')
        self.logs_bucket = os.getenv('LOGS_BUCKET')
        self.metrics_bucket = os.getenv('METRICS_BUCKET')
    
    def get_session(self) -> boto3.Session:
        """
        Get boto3 session with optional role assumption.
        
        Returns:
            Configured boto3 session
        """
        session = boto3.Session()
        
        if self.role_arn:
            sts_client = session.client('sts', config=self.boto_config)
            response = sts_client.assume_role(
                RoleArn=self.role_arn,
                RoleSessionName='application-session'
            )
            
            credentials = response['Credentials']
            session = boto3.Session(
                aws_access_key_id=credentials['AccessKeyId'],
                aws_secret_access_key=credentials['SecretAccessKey'],
                aws_session_token=credentials['SessionToken'],
                region_name=self.region
            )
        
        return session
    
    def get_s3_client(self) -> 'boto3.client':
        """
        Get configured S3 client.
        
        Returns:
            Configured S3 client
        """
        session = self.get_session()
        return session.client('s3', config=self.boto_config)
    
    def get_s3_resource(self) -> 'boto3.resource':
        """
        Get configured S3 resource.
        
        Returns:
            Configured S3 resource
        """
        session = self.get_session()
        return session.resource('s3')
    
    def get_bucket_config(self) -> Dict[str, str]:
        """
        Get bucket configuration.
        
        Returns:
            Dictionary with bucket names
            
        Raises:
            ValueError: If required bucket names are not configured
        """
        missing_buckets = []
        if not self.artifacts_bucket:
            missing_buckets.append('artifacts')
        if not self.logs_bucket:
            missing_buckets.append('logs')
        if not self.metrics_bucket:
            missing_buckets.append('metrics')
        
        if missing_buckets:
            raise ValueError(
                f"Missing bucket configuration for: {', '.join(missing_buckets)}. "
                "Set environment variables: ARTIFACTS_BUCKET, LOGS_BUCKET, METRICS_BUCKET"
            )
        
        return {
            'artifacts': self.artifacts_bucket,
            'logs': self.logs_bucket,
            'metrics': self.metrics_bucket
        }


# Global configuration instance
aws_config = AWSConfig()


def get_aws_config() -> AWSConfig:
    """
    Get global AWS configuration instance.
    
    Returns:
        AWSConfig instance
    """
    return aws_config


def reset_aws_config():
    """
    Reset global AWS configuration instance (useful for testing).
    """
    global aws_config
    aws_config = AWSConfig()


def initialize_from_terraform_outputs(terraform_outputs: Dict[str, Any]) -> None:
    """
    Initialize AWS configuration from Terraform outputs.
    
    Args:
        terraform_outputs: Dictionary of Terraform outputs
    """
    global aws_config
    
    # Reset global config to pick up new environment variables
    aws_config = AWSConfig()
    
    # Update bucket names from Terraform outputs
    if 'artifacts_bucket_name' in terraform_outputs:
        os.environ['ARTIFACTS_BUCKET'] = terraform_outputs['artifacts_bucket_name']['value']
    
    if 'logs_bucket_name' in terraform_outputs:
        os.environ['LOGS_BUCKET'] = terraform_outputs['logs_bucket_name']['value']
    
    if 'metrics_bucket_name' in terraform_outputs:
        os.environ['METRICS_BUCKET'] = terraform_outputs['metrics_bucket_name']['value']
    
    if 'iam_role_arn' in terraform_outputs:
        os.environ['AWS_ROLE_ARN'] = terraform_outputs['iam_role_arn']['value']
    
    # Reinitialize config with updated environment
    aws_config = AWSConfig()