import numpy as np
from typing import Dict, List, Tuple, Optional
from collections import deque


class OfflineDatasetAdapter:
    """
    Adapter for loading and preprocessing offline logged interactions
    for offline RL or behavior cloning pre-training.
    """
    
    def __init__(
        self,
        observation_dim: int,
        action_dim: int,
        max_buffer_size: int = 100000
    ):
        self.observation_dim = observation_dim
        self.action_dim = action_dim
        self.max_buffer_size = max_buffer_size
        
        self.observations = deque(maxlen=max_buffer_size)
        self.actions = deque(maxlen=max_buffer_size)
        self.rewards = deque(maxlen=max_buffer_size)
        self.next_observations = deque(maxlen=max_buffer_size)
        self.dones = deque(maxlen=max_buffer_size)
        
    def add_trajectory(
        self,
        observations: np.ndarray,
        actions: np.ndarray,
        rewards: np.ndarray,
        dones: np.ndarray
    ):
        """
        Add a trajectory of logged interactions to the dataset.
        
        Args:
            observations: Array of shape (T, obs_dim)
            actions: Array of shape (T, action_dim)
            rewards: Array of shape (T,)
            dones: Array of shape (T,)
        """
        trajectory_length = len(observations)
        
        for t in range(trajectory_length - 1):
            self.observations.append(observations[t])
            self.actions.append(actions[t])
            self.rewards.append(rewards[t])
            self.next_observations.append(observations[t + 1])
            self.dones.append(dones[t])
    
    def add_logged_interaction(
        self,
        observation: np.ndarray,
        action: np.ndarray,
        reward: float,
        next_observation: np.ndarray,
        done: bool
    ):
        """Add a single logged interaction."""
        self.observations.append(observation)
        self.actions.append(action)
        self.rewards.append(reward)
        self.next_observations.append(next_observation)
        self.dones.append(done)
    
    def sample_batch(self, batch_size: int) -> Dict[str, np.ndarray]:
        """
        Sample a random batch from the dataset.
        
        Args:
            batch_size: Number of samples to draw
            
        Returns:
            Dictionary containing batch data
        """
        if len(self.observations) < batch_size:
            raise ValueError(f"Not enough samples. Have {len(self.observations)}, need {batch_size}")
        
        indices = np.random.choice(len(self.observations), batch_size, replace=False)
        
        batch = {
            'observations': np.array([self.observations[i] for i in indices]),
            'actions': np.array([self.actions[i] for i in indices]),
            'rewards': np.array([self.rewards[i] for i in indices]),
            'next_observations': np.array([self.next_observations[i] for i in indices]),
            'dones': np.array([self.dones[i] for i in indices])
        }
        
        return batch
    
    def generate_synthetic_data(self, num_trajectories: int = 100, trajectory_length: int = 50):
        """
        Generate synthetic logged interactions for testing/bootstrapping.
        """
        for _ in range(num_trajectories):
            observations = np.random.randn(trajectory_length + 1, self.observation_dim).astype(np.float32)
            actions = np.random.randint(0, self.action_dim, size=(trajectory_length, 2))
            rewards = np.random.randn(trajectory_length) * 2 + 1  # Mean reward ~1
            dones = np.zeros(trajectory_length, dtype=bool)
            dones[-1] = True  # Mark end of trajectory
            
            self.add_trajectory(observations, actions, rewards, dones)
    
    def __len__(self) -> int:
        return len(self.observations)
    
    def get_statistics(self) -> Dict[str, float]:
        """Get dataset statistics."""
        if len(self) == 0:
            return {}
        
        rewards_array = np.array(self.rewards)
        return {
            'size': len(self),
            'mean_reward': float(np.mean(rewards_array)),
            'std_reward': float(np.std(rewards_array)),
            'min_reward': float(np.min(rewards_array)),
            'max_reward': float(np.max(rewards_array)),
        }


class CurriculumScheduler:
    """
    Curriculum learning scheduler that progressively increases task difficulty.
    """
    
    def __init__(
        self,
        stages: List[Dict[str, any]],
        transitions_per_stage: int = 10000
    ):
        """
        Args:
            stages: List of curriculum stages with parameters
            transitions_per_stage: Number of environment steps per stage
        """
        self.stages = stages
        self.transitions_per_stage = transitions_per_stage
        self.current_stage_idx = 0
        self.total_steps = 0
        
    def get_current_stage(self) -> Dict[str, any]:
        """Get the current curriculum stage parameters."""
        return self.stages[self.current_stage_idx]
    
    def step(self):
        """Update curriculum based on training progress."""
        self.total_steps += 1
        
        if self.total_steps >= (self.current_stage_idx + 1) * self.transitions_per_stage:
            if self.current_stage_idx < len(self.stages) - 1:
                self.current_stage_idx += 1
                print(f"Curriculum advanced to stage {self.current_stage_idx + 1}/{len(self.stages)}")
    
    def get_progress(self) -> float:
        """Get overall curriculum progress (0.0 to 1.0)."""
        return (self.current_stage_idx + 1) / len(self.stages)
    
    @staticmethod
    def create_default_curriculum() -> 'CurriculumScheduler':
        """Create a default curriculum for legal dialogue environment."""
        stages = [
            {
                'name': 'simple_tasks',
                'max_steps': 20,
                'task_types': ['contract_analysis', 'compliance_review'],
                'compliance_penalty': -5.0,
            },
            {
                'name': 'medium_tasks',
                'max_steps': 50,
                'task_types': ['contract_analysis', 'compliance_review', 'legal_research'],
                'compliance_penalty': -10.0,
            },
            {
                'name': 'complex_tasks',
                'max_steps': 100,
                'task_types': None,  # All tasks
                'compliance_penalty': -10.0,
            }
        ]
        
        return CurriculumScheduler(stages, transitions_per_stage=10000)
