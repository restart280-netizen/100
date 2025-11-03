import json
import pickle
import io
from typing import Optional, List, Dict
from datetime import datetime, timezone
import boto3
from botocore.exceptions import ClientError
import os

from .models import ModelState


class S3ModelStorage:
    def __init__(self, bucket_name: str, prefix: str = "models/recommender/", 
                 aws_access_key_id: Optional[str] = None,
                 aws_secret_access_key: Optional[str] = None,
                 endpoint_url: Optional[str] = None):
        self.bucket_name = bucket_name
        self.prefix = prefix
        
        session_kwargs = {}
        if aws_access_key_id and aws_secret_access_key:
            session_kwargs['aws_access_key_id'] = aws_access_key_id
            session_kwargs['aws_secret_access_key'] = aws_secret_access_key
        
        client_kwargs = {}
        if endpoint_url:
            client_kwargs['endpoint_url'] = endpoint_url
            
        self.s3_client = boto3.client('s3', **session_kwargs, **client_kwargs)
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self):
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
        except ClientError:
            try:
                self.s3_client.create_bucket(Bucket=self.bucket_name)
            except ClientError as e:
                print(f"Warning: Could not create bucket: {e}")
    
    def save_model(self, model_state: ModelState) -> str:
        version = model_state.version
        key = f"{self.prefix}{version}/model.pkl"
        metadata_key = f"{self.prefix}{version}/metadata.json"
        
        buffer = io.BytesIO()
        pickle.dump(model_state, buffer)
        buffer.seek(0)
        
        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=buffer.getvalue(),
            Metadata={
                'version': version,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'interaction_count': str(model_state.interaction_count)
            }
        )
        
        metadata = {
            'version': version,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'interaction_count': model_state.interaction_count,
            'num_users': len(model_state.user_id_map),
            'num_items': len(model_state.item_id_map),
            'num_embeddings': len(model_state.embeddings)
        }
        
        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=metadata_key,
            Body=json.dumps(metadata, indent=2),
            ContentType='application/json'
        )
        
        return version
    
    def load_model(self, version: Optional[str] = None) -> Optional[ModelState]:
        if version is None:
            version = self._get_latest_version()
            if version is None:
                return None
        
        key = f"{self.prefix}{version}/model.pkl"
        
        try:
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=key)
            buffer = io.BytesIO(response['Body'].read())
            model_state = pickle.load(buffer)
            return model_state
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                return None
            raise
    
    def list_versions(self) -> List[Dict]:
        versions = []
        
        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(
                Bucket=self.bucket_name,
                Prefix=self.prefix,
                Delimiter='/'
            )
            
            for page in pages:
                if 'CommonPrefixes' in page:
                    for prefix in page['CommonPrefixes']:
                        version_path = prefix['Prefix']
                        version = version_path.rstrip('/').split('/')[-1]
                        
                        metadata_key = f"{version_path}metadata.json"
                        try:
                            response = self.s3_client.get_object(
                                Bucket=self.bucket_name,
                                Key=metadata_key
                            )
                            metadata = json.loads(response['Body'].read())
                            versions.append(metadata)
                        except ClientError:
                            versions.append({'version': version})
            
            versions.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            return versions
        except ClientError:
            return []
    
    def _get_latest_version(self) -> Optional[str]:
        versions = self.list_versions()
        if versions:
            return versions[0]['version']
        return None
    
    def delete_version(self, version: str):
        prefix = f"{self.prefix}{version}/"
        
        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=self.bucket_name, Prefix=prefix)
            
            for page in pages:
                if 'Contents' in page:
                    objects = [{'Key': obj['Key']} for obj in page['Contents']]
                    if objects:
                        self.s3_client.delete_objects(
                            Bucket=self.bucket_name,
                            Delete={'Objects': objects}
                        )
        except ClientError as e:
            print(f"Error deleting version {version}: {e}")
