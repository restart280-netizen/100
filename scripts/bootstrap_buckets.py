#!/usr/bin/env python3
"""
Bootstrap script to create S3 buckets before Terraform deployment.
This script creates the necessary buckets for Terraform state management
when they don't exist yet.
"""

import boto3
import sys
import logging
from botocore.exceptions import ClientError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_s3_bucket(s3_client, bucket_name, region='us-east-1'):
    """
    Create an S3 bucket with proper configuration.
    
    Args:
        s3_client: Boto3 S3 client
        bucket_name: Name of the bucket to create
        region: AWS region
        
    Returns:
        bool: True if bucket created or already exists, False on error
    """
    try:
        # Check if bucket already exists
        s3_client.head_bucket(Bucket=bucket_name)
        logger.info(f"Bucket {bucket_name} already exists")
        return True
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == '404':
            # Bucket doesn't exist, create it
            try:
                if region == 'us-east-1':
                    # For us-east-1, don't specify location constraint
                    s3_client.create_bucket(Bucket=bucket_name)
                else:
                    s3_client.create_bucket(
                        Bucket=bucket_name,
                        CreateBucketConfiguration={'LocationConstraint': region}
                    )
                
                # Wait for bucket to exist
                s3_client.get_waiter('bucket_exists').wait(Bucket=bucket_name)
                
                # Configure bucket
                configure_bucket(s3_client, bucket_name)
                
                logger.info(f"Successfully created bucket: {bucket_name}")
                return True
            except ClientError as create_error:
                logger.error(f"Failed to create bucket {bucket_name}: {create_error}")
                return False
        else:
            logger.error(f"Error checking bucket {bucket_name}: {e}")
            return False


def configure_bucket(s3_client, bucket_name):
    """
    Configure S3 bucket with security best practices.
    
    Args:
        s3_client: Boto3 S3 client
        bucket_name: Name of the bucket to configure
    """
    # Block public access
    s3_client.put_public_access_block(
        Bucket=bucket_name,
        PublicAccessBlockConfiguration={
            'BlockPublicAcls': True,
            'BlockPublicPolicy': True,
            'IgnorePublicAcls': True,
            'RestrictPublicBuckets': True
        }
    )
    
    # Enable versioning
    s3_client.put_bucket_versioning(
        Bucket=bucket_name,
        VersioningConfiguration={'Status': 'Enabled'}
    )
    
    # Enable encryption
    s3_client.put_bucket_encryption(
        Bucket=bucket_name,
        ServerSideEncryptionConfiguration={
            'Rules': [
                {
                    'ApplyServerSideEncryptionByDefault': {
                        'SSEAlgorithm': 'AES256'
                    }
                }
            ]
        }
    )


def create_dynamodb_table(dynamodb_client, table_name):
    """
    Create DynamoDB table for Terraform state locking.
    
    Args:
        dynamodb_client: Boto3 DynamoDB client
        table_name: Name of the table to create
        
    Returns:
        bool: True if table created or already exists, False on error
    """
    try:
        # Check if table already exists
        dynamodb_client.describe_table(TableName=table_name)
        logger.info(f"DynamoDB table {table_name} already exists")
        return True
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'ResourceNotFoundException':
            try:
                dynamodb_client.create_table(
                    TableName=table_name,
                    KeySchema=[
                        {'AttributeName': 'LockID', 'KeyType': 'HASH'}
                    ],
                    AttributeDefinitions=[
                        {'AttributeName': 'LockID', 'AttributeType': 'S'}
                    ],
                    BillingMode='PAY_PER_REQUEST'
                )
                
                # Wait for table to exist
                dynamodb_client.get_waiter('table_exists').wait(TableName=table_name)
                
                logger.info(f"Successfully created DynamoDB table: {table_name}")
                return True
            except ClientError as create_error:
                logger.error(f"Failed to create DynamoDB table {table_name}: {create_error}")
                return False
        else:
            logger.error(f"Error checking DynamoDB table {table_name}: {e}")
            return False


def main():
    """Main bootstrap function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Bootstrap S3 buckets for Terraform')
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    parser.add_argument('--project', default='storage-infrastructure', help='Project name')
    parser.add_argument('--environment', default='dev', help='Environment name')
    
    args = parser.parse_args()
    
    try:
        # Initialize AWS clients
        s3_client = boto3.client('s3', region_name=args.region)
        dynamodb_client = boto3.client('dynamodb', region_name=args.region)
        
        # Bucket names to create
        state_bucket_name = f"{args.project}-terraform-state-{args.environment}"
        
        # Create state bucket
        if not create_s3_bucket(s3_client, state_bucket_name, args.region):
            logger.error("Failed to create state bucket")
            sys.exit(1)
        
        # Create DynamoDB table for state locking
        table_name = f"{args.project}-terraform-state-lock-{args.environment}"
        if not create_dynamodb_table(dynamodb_client, table_name):
            logger.error("Failed to create DynamoDB table")
            sys.exit(1)
        
        logger.info("Bootstrap completed successfully!")
        logger.info(f"State bucket: {state_bucket_name}")
        logger.info(f"Lock table: {table_name}")
        
    except Exception as e:
        logger.error(f"Bootstrap failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()