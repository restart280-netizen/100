import os
import zipfile
from typing import Optional
import boto3
from moto import mock_aws
import tempfile
import shutil


class S3PolicyStorage:
    """
    Storage interface for saving and loading RL policy artifacts to/from S3.
    Supports both real S3 and mocked S3 for testing.
    """
    
    def __init__(
        self,
        bucket_name: str = 'legal-dialogue-policies',
        use_mock: bool = True,
        region_name: str = 'us-east-1'
    ):
        self.bucket_name = bucket_name
        self.use_mock = use_mock
        self.region_name = region_name
        
        if use_mock:
            self.mock_s3 = mock_aws()
            self.mock_s3.start()
        
        self.s3_client = boto3.client('s3', region_name=region_name)
        self.s3_resource = boto3.resource('s3', region_name=region_name)
        
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self):
        """Create bucket if it doesn't exist."""
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
        except:
            self.s3_client.create_bucket(Bucket=self.bucket_name)
    
    def save_policy(
        self,
        model_path: str,
        policy_name: str,
        metadata: Optional[dict] = None
    ) -> str:
        """
        Save a policy model to S3.
        
        Args:
            model_path: Local path to the model file (.zip for SB3 models)
            policy_name: Name identifier for the policy
            metadata: Optional metadata dictionary
            
        Returns:
            S3 key of the uploaded policy
        """
        s3_key = f"policies/{policy_name}.zip"
        
        self.s3_client.upload_file(model_path, self.bucket_name, s3_key)
        
        if metadata:
            metadata_key = f"policies/{policy_name}_metadata.txt"
            metadata_str = str(metadata)
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=metadata_key,
                Body=metadata_str.encode('utf-8')
            )
        
        return s3_key
    
    def load_policy(
        self,
        policy_name: str,
        download_path: Optional[str] = None
    ) -> str:
        """
        Load a policy model from S3.
        
        Args:
            policy_name: Name identifier for the policy
            download_path: Local path to save the model. If None, uses temp directory
            
        Returns:
            Local path to the downloaded model
        """
        s3_key = f"policies/{policy_name}.zip"
        
        if download_path is None:
            download_path = os.path.join(tempfile.gettempdir(), f"{policy_name}.zip")
        
        self.s3_client.download_file(self.bucket_name, s3_key, download_path)
        
        return download_path
    
    def list_policies(self) -> list:
        """List all available policies in S3."""
        response = self.s3_client.list_objects_v2(
            Bucket=self.bucket_name,
            Prefix='policies/'
        )
        
        if 'Contents' not in response:
            return []
        
        policies = []
        for obj in response['Contents']:
            key = obj['Key']
            if key.endswith('.zip') and not key.endswith('_metadata.txt'):
                policy_name = os.path.basename(key).replace('.zip', '')
                policies.append({
                    'name': policy_name,
                    'key': key,
                    'last_modified': obj['LastModified'],
                    'size': obj['Size']
                })
        
        return policies
    
    def delete_policy(self, policy_name: str):
        """Delete a policy from S3."""
        s3_key = f"policies/{policy_name}.zip"
        metadata_key = f"policies/{policy_name}_metadata.txt"
        
        self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
        
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=metadata_key)
        except:
            pass
    
    def save_training_run(
        self,
        local_dir: str,
        run_name: str
    ) -> str:
        """
        Save an entire training run directory to S3.
        
        Args:
            local_dir: Local directory containing training artifacts
            run_name: Name for the training run
            
        Returns:
            S3 prefix for the run
        """
        # Create a zip archive of the training directory
        zip_path = os.path.join(tempfile.gettempdir(), f"{run_name}.zip")
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(local_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, local_dir)
                    zipf.write(file_path, arcname)
        
        # Upload to S3
        s3_key = f"training_runs/{run_name}.zip"
        self.s3_client.upload_file(zip_path, self.bucket_name, s3_key)
        
        # Clean up temp file
        os.remove(zip_path)
        
        return s3_key
    
    def cleanup(self):
        """Clean up resources (stop mock if used)."""
        if self.use_mock:
            self.mock_s3.stop()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
