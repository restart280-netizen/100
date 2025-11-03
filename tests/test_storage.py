import pytest
import os
import tempfile
import zipfile

from legal_dialogue_rl.storage import S3PolicyStorage


class TestS3PolicyStorage:
    """Test suite for S3PolicyStorage with mocked S3."""
    
    def test_storage_creation(self):
        """Test storage can be created with mock."""
        storage = S3PolicyStorage(use_mock=True)
        assert storage is not None
        assert storage.bucket_name is not None
        storage.cleanup()
    
    def test_bucket_creation(self):
        """Test that bucket is created on initialization."""
        storage = S3PolicyStorage(use_mock=True)
        
        response = storage.s3_client.list_buckets()
        bucket_names = [b['Name'] for b in response['Buckets']]
        
        assert storage.bucket_name in bucket_names
        storage.cleanup()
    
    def test_save_and_load_policy(self):
        """Test saving and loading policy files."""
        storage = S3PolicyStorage(use_mock=True)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.zip', delete=False) as f:
            f.write('mock model data')
            temp_model_path = f.name
        
        try:
            s3_key = storage.save_policy(
                model_path=temp_model_path,
                policy_name='test_policy',
                metadata={'algorithm': 'PPO', 'timesteps': 10000}
            )
            
            assert s3_key is not None
            assert 'test_policy' in s3_key
            
            downloaded_path = storage.load_policy('test_policy')
            assert os.path.exists(downloaded_path)
            
            with open(downloaded_path, 'r') as f:
                content = f.read()
                assert content == 'mock model data'
            
            os.remove(downloaded_path)
        
        finally:
            os.remove(temp_model_path)
            storage.cleanup()
    
    def test_list_policies(self):
        """Test listing policies in storage."""
        storage = S3PolicyStorage(use_mock=True)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.zip', delete=False) as f:
            f.write('model 1')
            temp_path1 = f.name
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.zip', delete=False) as f:
            f.write('model 2')
            temp_path2 = f.name
        
        try:
            storage.save_policy(temp_path1, 'policy_1')
            storage.save_policy(temp_path2, 'policy_2')
            
            policies = storage.list_policies()
            
            assert len(policies) >= 2
            policy_names = [p['name'] for p in policies]
            assert 'policy_1' in policy_names
            assert 'policy_2' in policy_names
        
        finally:
            os.remove(temp_path1)
            os.remove(temp_path2)
            storage.cleanup()
    
    def test_delete_policy(self):
        """Test deleting a policy."""
        storage = S3PolicyStorage(use_mock=True)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.zip', delete=False) as f:
            f.write('model data')
            temp_path = f.name
        
        try:
            storage.save_policy(temp_path, 'policy_to_delete')
            
            policies_before = storage.list_policies()
            names_before = [p['name'] for p in policies_before]
            assert 'policy_to_delete' in names_before
            
            storage.delete_policy('policy_to_delete')
            
            policies_after = storage.list_policies()
            names_after = [p['name'] for p in policies_after]
            assert 'policy_to_delete' not in names_after
        
        finally:
            os.remove(temp_path)
            storage.cleanup()
    
    def test_save_training_run(self):
        """Test saving entire training run directory."""
        storage = S3PolicyStorage(use_mock=True)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            with open(os.path.join(temp_dir, 'model.zip'), 'w') as f:
                f.write('model data')
            
            with open(os.path.join(temp_dir, 'config.yaml'), 'w') as f:
                f.write('config: test')
            
            os.makedirs(os.path.join(temp_dir, 'logs'))
            with open(os.path.join(temp_dir, 'logs', 'training.log'), 'w') as f:
                f.write('training logs')
            
            s3_key = storage.save_training_run(temp_dir, 'test_run')
            
            assert s3_key is not None
            assert 'test_run' in s3_key
            
            response = storage.s3_client.list_objects_v2(
                Bucket=storage.bucket_name,
                Prefix='training_runs/'
            )
            
            assert 'Contents' in response
            keys = [obj['Key'] for obj in response['Contents']]
            assert any('test_run' in key for key in keys)
        
        storage.cleanup()
    
    def test_context_manager(self):
        """Test storage works as context manager."""
        with S3PolicyStorage(use_mock=True) as storage:
            assert storage is not None
            assert storage.bucket_name is not None
    
    def test_empty_list_policies(self):
        """Test listing policies when none exist."""
        storage = S3PolicyStorage(use_mock=True)
        policies = storage.list_policies()
        assert policies == []
        storage.cleanup()
    
    def test_save_policy_with_metadata(self):
        """Test saving policy with metadata."""
        storage = S3PolicyStorage(use_mock=True)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.zip', delete=False) as f:
            f.write('model data')
            temp_path = f.name
        
        try:
            metadata = {
                'algorithm': 'SAC',
                'timesteps': 50000,
                'reward': 100.5
            }
            
            storage.save_policy(temp_path, 'policy_with_metadata', metadata)
            
            metadata_key = 'policies/policy_with_metadata_metadata.txt'
            response = storage.s3_client.get_object(
                Bucket=storage.bucket_name,
                Key=metadata_key
            )
            
            metadata_content = response['Body'].read().decode('utf-8')
            assert 'SAC' in metadata_content
            assert '50000' in metadata_content
        
        finally:
            os.remove(temp_path)
            storage.cleanup()
