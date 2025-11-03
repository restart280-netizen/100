"""
Storage client for interacting with S3 buckets.
Provides high-level interface for artifacts, logs, and metrics storage.
"""

import os
import json
import logging
from typing import Optional, List, Dict, Any, BinaryIO
from datetime import datetime
from botocore.exceptions import ClientError, NoCredentialsError

from .aws_config import get_aws_config

logger = logging.getLogger(__name__)


class StorageClient:
    """High-level storage client for S3 operations."""
    
    def __init__(self):
        """Initialize storage client with AWS configuration."""
        self.aws_config = get_aws_config()
        self.s3_client = self.aws_config.get_s3_client()
        self.s3_resource = self.aws_config.get_s3_resource()
        self.bucket_config = self.aws_config.get_bucket_config()
    
    def upload_artifact(self, key: str, data: bytes, metadata: Optional[Dict[str, str]] = None) -> bool:
        """
        Upload an artifact to the artifacts bucket.
        
        Args:
            key: S3 object key
            data: Binary data to upload
            metadata: Optional metadata dictionary
            
        Returns:
            True if upload successful, False otherwise
        """
        try:
            extra_args = {}
            if metadata:
                extra_args['Metadata'] = metadata
            
            self.s3_client.put_object(
                Bucket=self.bucket_config['artifacts'],
                Key=key,
                Body=data,
                **extra_args
            )
            
            logger.info(f"Uploaded artifact: {key}")
            return True
            
        except (ClientError, Exception) as e:
            logger.error(f"Failed to upload artifact {key}: {e}")
            return False
    
    def download_artifact(self, key: str) -> Optional[bytes]:
        """
        Download an artifact from the artifacts bucket.
        
        Args:
            key: S3 object key
            
        Returns:
            Binary data if download successful, None otherwise
        """
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_config['artifacts'],
                Key=key
            )
            
            data = response['Body'].read()
            logger.info(f"Downloaded artifact: {key}")
            return data
            
        except (ClientError, Exception) as e:
            logger.error(f"Failed to download artifact {key}: {e}")
            return None
    
    def list_artifacts(self, prefix: str = "") -> List[str]:
        """
        List artifacts in the artifacts bucket.
        
        Args:
            prefix: Optional prefix to filter objects
            
        Returns:
            List of object keys
        """
        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')
            page_iterator = paginator.paginate(
                Bucket=self.bucket_config['artifacts'],
                Prefix=prefix
            )
            
            objects = []
            for page in page_iterator:
                if 'Contents' in page:
                    objects.extend([obj['Key'] for obj in page['Contents']])
            
            return objects
            
        except (ClientError, Exception) as e:
            logger.error(f"Failed to list artifacts: {e}")
            return []
    
    def upload_log(self, log_type: str, content: str, timestamp: Optional[datetime] = None) -> bool:
        """
        Upload log content to the logs bucket.
        
        Args:
            log_type: Type of log (e.g., 'application', 'error', 'access')
            content: Log content
            timestamp: Optional timestamp for the log
            
        Returns:
            True if upload successful, False otherwise
        """
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            key = f"logs/{log_type}/{timestamp.strftime('%Y/%m/%d')}/{timestamp.strftime('%H_%M_%S')}.log"
            
            self.s3_client.put_object(
                Bucket=self.bucket_config['logs'],
                Key=key,
                Body=content.encode('utf-8'),
                ContentType='text/plain'
            )
            
            logger.info(f"Uploaded log: {key}")
            return True
            
        except (ClientError, Exception) as e:
            logger.error(f"Failed to upload log: {e}")
            return False
    
    def upload_metrics(self, metrics: Dict[str, Any], timestamp: Optional[datetime] = None) -> bool:
        """
        Upload metrics data to the metrics bucket.
        
        Args:
            metrics: Metrics data dictionary
            timestamp: Optional timestamp for the metrics
            
        Returns:
            True if upload successful, False otherwise
        """
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            key = f"metrics/{timestamp.strftime('%Y/%m/%d')}/{timestamp.strftime('%H_%M_%S')}.json"
            
            self.s3_client.put_object(
                Bucket=self.bucket_config['metrics'],
                Key=key,
                Body=json.dumps(metrics, default=str).encode('utf-8'),
                ContentType='application/json'
            )
            
            logger.info(f"Uploaded metrics: {key}")
            return True
            
        except (ClientError, Exception) as e:
            logger.error(f"Failed to upload metrics: {e}")
            return False
    
    def delete_object(self, bucket_type: str, key: str) -> bool:
        """
        Delete an object from specified bucket.
        
        Args:
            bucket_type: Type of bucket ('artifacts', 'logs', 'metrics')
            key: S3 object key
            
        Returns:
            True if deletion successful, False otherwise
        """
        if bucket_type not in self.bucket_config:
            logger.error(f"Invalid bucket type: {bucket_type}")
            return False
        
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_config[bucket_type],
                Key=key
            )
            
            logger.info(f"Deleted object {key} from {bucket_type} bucket")
            return True
            
        except (ClientError, Exception) as e:
            logger.error(f"Failed to delete object {key}: {e}")
            return False
    
    def get_bucket_info(self, bucket_type: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a bucket.
        
        Args:
            bucket_type: Type of bucket ('artifacts', 'logs', 'metrics')
            
        Returns:
            Bucket information dictionary or None if error
        """
        if bucket_type not in self.bucket_config:
            logger.error(f"Invalid bucket type: {bucket_type}")
            return None
        
        try:
            bucket = self.s3_resource.Bucket(self.bucket_config[bucket_type])
            
            # Get bucket location
            location = self.s3_client.get_bucket_location(
                Bucket=self.bucket_config[bucket_type]
            )
            
            # Count objects
            object_count = sum(1 for _ in bucket.objects.all())
            
            return {
                'name': self.bucket_config[bucket_type],
                'region': location.get('LocationConstraint') or 'us-east-1',
                'object_count': object_count
            }
            
        except (ClientError, Exception) as e:
            logger.error(f"Failed to get bucket info for {bucket_type}: {e}")
            return None
    
    def test_connectivity(self) -> bool:
        """
        Test connectivity to all configured buckets.
        
        Returns:
            True if all buckets are accessible, False otherwise
        """
        all_accessible = True
        
        for bucket_type, bucket_name in self.bucket_config.items():
            try:
                self.s3_client.head_bucket(Bucket=bucket_name)
                logger.info(f"Successfully connected to {bucket_type} bucket: {bucket_name}")
            except (ClientError, Exception) as e:
                logger.error(f"Failed to connect to {bucket_type} bucket {bucket_name}: {e}")
                all_accessible = False
        
        return all_accessible


# Global storage client instance (lazy initialization)
storage_client = None


def get_storage_client() -> StorageClient:
    """
    Get global storage client instance (lazy initialization).
    
    Returns:
        StorageClient instance
    """
    global storage_client
    if storage_client is None:
        storage_client = StorageClient()
    return storage_client


def reset_storage_client():
    """
    Reset the global storage client instance (useful for testing).
    """
    global storage_client
    storage_client = None