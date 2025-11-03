import pytest
import numpy as np
import gymnasium as gym

from legal_dialogue_rl.environment import LegalDialogueEnv


class TestLegalDialogueEnv:
    """Test suite for LegalDialogueEnv."""
    
    def test_environment_creation(self):
        """Test that environment can be created successfully."""
        env = LegalDialogueEnv()
        assert env is not None
        assert isinstance(env.observation_space, gym.spaces.Box)
        assert isinstance(env.action_space, gym.spaces.MultiDiscrete)
    
    def test_observation_space_shape(self):
        """Test observation space has correct shape."""
        context_dim = 64
        profile_dim = 16
        env = LegalDialogueEnv(context_dim=context_dim, profile_dim=profile_dim)
        
        expected_dim = context_dim + profile_dim + len(env.LEGAL_TASKS) + 1 + 3
        assert env.observation_space.shape == (expected_dim,)
    
    def test_action_space_shape(self):
        """Test action space has correct dimensions."""
        env = LegalDialogueEnv()
        
        assert len(env.action_space.nvec) == 2
        assert env.action_space.nvec[0] == len(env.TEMPLATES)
        assert env.action_space.nvec[1] == len(env.STRATEGIES)
    
    def test_reset(self):
        """Test environment reset."""
        env = LegalDialogueEnv()
        obs, info = env.reset(seed=42)
        
        assert obs is not None
        assert env.observation_space.contains(obs)
        assert isinstance(info, dict)
        assert 'step' in info
        assert 'task' in info
        assert info['step'] == 0
        assert env.current_task in env.LEGAL_TASKS
    
    def test_step(self):
        """Test environment step logic."""
        env = LegalDialogueEnv()
        env.reset(seed=42)
        
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        
        assert env.observation_space.contains(obs)
        assert isinstance(reward, (int, float))
        assert isinstance(terminated, bool)
        assert isinstance(truncated, bool)
        assert isinstance(info, dict)
        assert 'template' in info
        assert 'strategy' in info
        assert 'compliance_violation' in info
        assert 'task_completed' in info
    
    def test_step_counter(self):
        """Test that step counter increments correctly."""
        env = LegalDialogueEnv()
        env.reset(seed=42)
        
        for i in range(5):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            assert info['step'] == i + 1
            
            if terminated or truncated:
                break
    
    def test_episode_termination(self):
        """Test episode termination conditions."""
        env = LegalDialogueEnv(max_steps=10)
        env.reset(seed=42)
        
        terminated = False
        truncated = False
        steps = 0
        
        while not (terminated or truncated) and steps < 20:
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            steps += 1
        
        assert steps <= env.max_steps or terminated
    
    def test_compliance_flags(self):
        """Test compliance flag updates."""
        env = LegalDialogueEnv()
        obs, info = env.reset(seed=42)
        
        assert 'compliance_flags' in info
        assert len(info['compliance_flags']) == 3
        assert np.all(info['compliance_flags'] >= 0)
        assert np.all(info['compliance_flags'] <= 1)
    
    def test_conversation_history(self):
        """Test conversation history tracking."""
        env = LegalDialogueEnv()
        env.reset(seed=42)
        
        for i in range(3):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            
            assert len(env.conversation_history) == i + 1
            assert env.conversation_history[-1]['step'] == i
            
            if terminated or truncated:
                break
    
    def test_reward_calculation(self):
        """Test reward calculation is within reasonable bounds."""
        env = LegalDialogueEnv()
        env.reset(seed=42)
        
        rewards = []
        for _ in range(10):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            rewards.append(reward)
            
            if terminated or truncated:
                break
        
        assert len(rewards) > 0
        assert all(isinstance(r, (int, float)) for r in rewards)
        assert all(r > -100 and r < 100 for r in rewards)
    
    def test_deterministic_reset(self):
        """Test that reset with same seed produces same initial state."""
        env1 = LegalDialogueEnv()
        env2 = LegalDialogueEnv()
        
        obs1, info1 = env1.reset(seed=42)
        obs2, info2 = env2.reset(seed=42)
        
        np.testing.assert_array_equal(obs1, obs2)
        assert info1['task'] == info2['task']
    
    def test_gymnasium_registration(self):
        """Test that environment is registered with Gymnasium."""
        env = gym.make('LegalDialogue-v0')
        assert env is not None
        assert isinstance(env.unwrapped, LegalDialogueEnv)
    
    def test_task_completion_bonus(self):
        """Test that task completion provides bonus reward."""
        env = LegalDialogueEnv(task_completion_bonus=100.0)
        env.reset(seed=42)
        
        completed = False
        max_reward = float('-inf')
        
        for _ in range(50):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            max_reward = max(max_reward, reward)
            
            if info.get('task_completed', False):
                completed = True
                assert reward > 50.0
                break
            
            if terminated or truncated:
                break
    
    def test_compliance_penalty(self):
        """Test that compliance violations incur penalty."""
        env = LegalDialogueEnv(compliance_penalty=-100.0)
        env.reset(seed=42)
        
        violation_found = False
        
        for _ in range(100):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            
            if info.get('compliance_violation', False):
                violation_found = True
                assert reward < -50.0
                break
            
            if terminated or truncated:
                env.reset()
    
    def test_render_method(self):
        """Test that render method doesn't crash."""
        env = LegalDialogueEnv()
        env.reset(seed=42)
        
        action = env.action_space.sample()
        env.step(action)
        
        try:
            env.render()
        except Exception as e:
            pytest.fail(f"Render method raised exception: {e}")
