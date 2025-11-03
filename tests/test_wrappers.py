import pytest
import numpy as np

from legal_dialogue_rl.environment import LegalDialogueEnv
from legal_dialogue_rl.wrappers import (
    FlattenActionWrapper,
    SafetyConstraintWrapper,
    RewardShapingWrapper
)


class TestFlattenActionWrapper:
    """Test suite for FlattenActionWrapper."""
    
    def test_wrapper_creation(self):
        """Test wrapper can be created."""
        env = LegalDialogueEnv()
        wrapped_env = FlattenActionWrapper(env)
        assert wrapped_env is not None
    
    def test_action_space_conversion(self):
        """Test action space is converted to discrete."""
        env = LegalDialogueEnv()
        wrapped_env = FlattenActionWrapper(env)
        
        from gymnasium.spaces import Discrete
        assert isinstance(wrapped_env.action_space, Discrete)
        
        expected_actions = int(np.prod(env.action_space.nvec))
        assert wrapped_env.action_space.n == expected_actions
    
    def test_action_conversion(self):
        """Test action conversion from flat to multi-discrete."""
        env = LegalDialogueEnv()
        wrapped_env = FlattenActionWrapper(env)
        
        flat_action = 0
        multi_action = wrapped_env.action(flat_action)
        
        assert len(multi_action) == 2
        assert multi_action[0] == 0
        assert multi_action[1] == 0
    
    def test_reverse_action_conversion(self):
        """Test reverse action conversion."""
        env = LegalDialogueEnv()
        wrapped_env = FlattenActionWrapper(env)
        
        multi_action = np.array([2, 3])
        flat_action = wrapped_env.reverse_action(multi_action)
        
        assert isinstance(flat_action, int)
        
        reconstructed = wrapped_env.action(flat_action)
        np.testing.assert_array_equal(reconstructed, multi_action)
    
    def test_step_with_wrapped_actions(self):
        """Test stepping through environment with wrapped actions."""
        env = LegalDialogueEnv()
        wrapped_env = FlattenActionWrapper(env)
        
        wrapped_env.reset(seed=42)
        
        action = wrapped_env.action_space.sample()
        obs, reward, terminated, truncated, info = wrapped_env.step(action)
        
        assert obs is not None
        assert isinstance(reward, (int, float))
    
    def test_full_action_range(self):
        """Test all flat actions can be converted."""
        env = LegalDialogueEnv()
        wrapped_env = FlattenActionWrapper(env)
        
        for flat_action in range(wrapped_env.action_space.n):
            multi_action = wrapped_env.action(flat_action)
            assert len(multi_action) == 2
            assert 0 <= multi_action[0] < len(env.TEMPLATES)
            assert 0 <= multi_action[1] < len(env.STRATEGIES)


class TestSafetyConstraintWrapper:
    """Test suite for SafetyConstraintWrapper."""
    
    def test_wrapper_creation(self):
        """Test safety wrapper can be created."""
        env = LegalDialogueEnv()
        wrapped_env = SafetyConstraintWrapper(env, max_compliance_violations=3)
        assert wrapped_env is not None
    
    def test_violation_counter_reset(self):
        """Test violation counter resets on environment reset."""
        env = LegalDialogueEnv()
        wrapped_env = SafetyConstraintWrapper(env, max_compliance_violations=3)
        
        wrapped_env.reset(seed=42)
        assert wrapped_env.compliance_violation_count == 0
        
        wrapped_env.reset(seed=42)
        assert wrapped_env.compliance_violation_count == 0
    
    def test_compliance_violation_tracking(self):
        """Test that compliance violations are tracked."""
        env = LegalDialogueEnv()
        wrapped_env = SafetyConstraintWrapper(env, max_compliance_violations=2)
        wrapped_env.reset(seed=42)
        
        initial_count = wrapped_env.compliance_violation_count
        assert initial_count == 0
    
    def test_step_with_safety(self):
        """Test stepping through environment with safety wrapper."""
        env = LegalDialogueEnv()
        wrapped_env = SafetyConstraintWrapper(env, max_compliance_violations=5)
        wrapped_env.reset(seed=42)
        
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = wrapped_env.step(action)
        
        assert obs is not None
        assert isinstance(reward, (int, float))


class TestRewardShapingWrapper:
    """Test suite for RewardShapingWrapper."""
    
    def test_wrapper_creation(self):
        """Test reward shaping wrapper can be created."""
        env = LegalDialogueEnv()
        wrapped_env = RewardShapingWrapper(env, diversity_bonus=0.1)
        assert wrapped_env is not None
    
    def test_action_diversity_tracking(self):
        """Test that action diversity is tracked."""
        env = LegalDialogueEnv()
        wrapped_env = RewardShapingWrapper(env, diversity_bonus=0.1)
        wrapped_env.reset(seed=42)
        
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = wrapped_env.step(action)
        
        assert 'action_diversity' in info
        assert 0.0 <= info['action_diversity'] <= 1.0
    
    def test_diversity_bonus_applied(self):
        """Test that diversity bonus is applied to rewards."""
        env = LegalDialogueEnv()
        wrapped_env = RewardShapingWrapper(env, diversity_bonus=1.0)
        wrapped_env.reset(seed=42)
        
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = wrapped_env.step(action)
        
        assert info['action_diversity'] > 0
    
    def test_action_count_reset(self):
        """Test action counts reset on environment reset."""
        env = LegalDialogueEnv()
        wrapped_env = RewardShapingWrapper(env, diversity_bonus=0.1)
        
        wrapped_env.reset(seed=42)
        action = env.action_space.sample()
        wrapped_env.step(action)
        
        wrapped_env.reset(seed=42)
        assert len(wrapped_env.action_counts) == 0
    
    def test_multiple_steps(self):
        """Test reward shaping over multiple steps."""
        env = LegalDialogueEnv()
        wrapped_env = RewardShapingWrapper(env, diversity_bonus=0.5)
        wrapped_env.reset(seed=42)
        
        diversities = []
        for _ in range(5):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = wrapped_env.step(action)
            diversities.append(info['action_diversity'])
            
            if terminated or truncated:
                break
        
        assert len(diversities) > 0
        assert all(0.0 <= d <= 1.0 for d in diversities)
