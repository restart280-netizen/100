import pytest
import numpy as np

from legal_dialogue_rl.offline_dataset import OfflineDatasetAdapter, CurriculumScheduler


class TestOfflineDatasetAdapter:
    """Test suite for OfflineDatasetAdapter."""
    
    def test_dataset_creation(self):
        """Test dataset can be created."""
        dataset = OfflineDatasetAdapter(
            observation_dim=64,
            action_dim=2,
            max_buffer_size=1000
        )
        assert dataset is not None
        assert len(dataset) == 0
    
    def test_add_trajectory(self):
        """Test adding trajectories to dataset."""
        dataset = OfflineDatasetAdapter(observation_dim=10, action_dim=2)
        
        trajectory_length = 50
        observations = np.random.randn(trajectory_length, 10).astype(np.float32)
        actions = np.random.randint(0, 5, size=(trajectory_length, 2))
        rewards = np.random.randn(trajectory_length)
        dones = np.zeros(trajectory_length, dtype=bool)
        
        dataset.add_trajectory(observations, actions, rewards, dones)
        
        assert len(dataset) == trajectory_length - 1
    
    def test_add_single_interaction(self):
        """Test adding single interactions."""
        dataset = OfflineDatasetAdapter(observation_dim=10, action_dim=2)
        
        observation = np.random.randn(10).astype(np.float32)
        action = np.array([1, 2])
        reward = 1.5
        next_observation = np.random.randn(10).astype(np.float32)
        done = False
        
        dataset.add_logged_interaction(observation, action, reward, next_observation, done)
        
        assert len(dataset) == 1
    
    def test_sample_batch(self):
        """Test sampling batches from dataset."""
        dataset = OfflineDatasetAdapter(observation_dim=10, action_dim=2)
        dataset.generate_synthetic_data(num_trajectories=10, trajectory_length=50)
        
        batch_size = 32
        batch = dataset.sample_batch(batch_size)
        
        assert 'observations' in batch
        assert 'actions' in batch
        assert 'rewards' in batch
        assert 'next_observations' in batch
        assert 'dones' in batch
        
        assert batch['observations'].shape == (batch_size, 10)
        assert batch['actions'].shape[0] == batch_size
        assert batch['rewards'].shape == (batch_size,)
        assert batch['next_observations'].shape == (batch_size, 10)
        assert batch['dones'].shape == (batch_size,)
    
    def test_sample_batch_insufficient_data(self):
        """Test that sampling fails with insufficient data."""
        dataset = OfflineDatasetAdapter(observation_dim=10, action_dim=2)
        
        with pytest.raises(ValueError):
            dataset.sample_batch(100)
    
    def test_generate_synthetic_data(self):
        """Test synthetic data generation."""
        dataset = OfflineDatasetAdapter(observation_dim=10, action_dim=2)
        
        num_trajectories = 20
        trajectory_length = 30
        dataset.generate_synthetic_data(num_trajectories, trajectory_length)
        
        expected_size = num_trajectories * trajectory_length
        assert len(dataset) == expected_size
    
    def test_get_statistics(self):
        """Test dataset statistics computation."""
        dataset = OfflineDatasetAdapter(observation_dim=10, action_dim=2)
        dataset.generate_synthetic_data(num_trajectories=10, trajectory_length=50)
        
        stats = dataset.get_statistics()
        
        assert 'size' in stats
        assert 'mean_reward' in stats
        assert 'std_reward' in stats
        assert 'min_reward' in stats
        assert 'max_reward' in stats
        assert stats['size'] == len(dataset)
    
    def test_empty_dataset_statistics(self):
        """Test statistics on empty dataset."""
        dataset = OfflineDatasetAdapter(observation_dim=10, action_dim=2)
        stats = dataset.get_statistics()
        assert stats == {}
    
    def test_buffer_max_size(self):
        """Test that buffer respects max size."""
        max_size = 100
        dataset = OfflineDatasetAdapter(
            observation_dim=10,
            action_dim=2,
            max_buffer_size=max_size
        )
        
        dataset.generate_synthetic_data(num_trajectories=5, trajectory_length=50)
        
        assert len(dataset) <= max_size


class TestCurriculumScheduler:
    """Test suite for CurriculumScheduler."""
    
    def test_scheduler_creation(self):
        """Test curriculum scheduler can be created."""
        stages = [
            {'name': 'easy', 'difficulty': 1},
            {'name': 'medium', 'difficulty': 2},
            {'name': 'hard', 'difficulty': 3}
        ]
        scheduler = CurriculumScheduler(stages, transitions_per_stage=1000)
        
        assert scheduler is not None
        assert len(scheduler.stages) == 3
        assert scheduler.current_stage_idx == 0
    
    def test_get_current_stage(self):
        """Test getting current stage."""
        stages = [
            {'name': 'easy', 'difficulty': 1},
            {'name': 'medium', 'difficulty': 2}
        ]
        scheduler = CurriculumScheduler(stages)
        
        stage = scheduler.get_current_stage()
        assert stage['name'] == 'easy'
        assert stage['difficulty'] == 1
    
    def test_stage_progression(self):
        """Test curriculum stage progression."""
        stages = [
            {'name': 'stage1', 'value': 1},
            {'name': 'stage2', 'value': 2},
            {'name': 'stage3', 'value': 3}
        ]
        transitions_per_stage = 100
        scheduler = CurriculumScheduler(stages, transitions_per_stage)
        
        for _ in range(transitions_per_stage):
            scheduler.step()
        
        stage = scheduler.get_current_stage()
        assert stage['name'] == 'stage2'
        
        for _ in range(transitions_per_stage):
            scheduler.step()
        
        stage = scheduler.get_current_stage()
        assert stage['name'] == 'stage3'
    
    def test_final_stage_maintained(self):
        """Test that final stage is maintained after completion."""
        stages = [
            {'name': 'stage1', 'value': 1},
            {'name': 'stage2', 'value': 2}
        ]
        scheduler = CurriculumScheduler(stages, transitions_per_stage=10)
        
        for _ in range(100):
            scheduler.step()
        
        stage = scheduler.get_current_stage()
        assert stage['name'] == 'stage2'
    
    def test_get_progress(self):
        """Test progress calculation."""
        stages = [
            {'name': 'stage1'},
            {'name': 'stage2'},
            {'name': 'stage3'},
            {'name': 'stage4'}
        ]
        scheduler = CurriculumScheduler(stages, transitions_per_stage=100)
        
        progress = scheduler.get_progress()
        assert progress == 0.25
        
        for _ in range(100):
            scheduler.step()
        
        progress = scheduler.get_progress()
        assert progress == 0.5
    
    def test_create_default_curriculum(self):
        """Test default curriculum creation."""
        scheduler = CurriculumScheduler.create_default_curriculum()
        
        assert scheduler is not None
        assert len(scheduler.stages) == 3
        
        stage = scheduler.get_current_stage()
        assert 'name' in stage
        assert 'max_steps' in stage
        assert 'task_types' in stage
        assert 'compliance_penalty' in stage
