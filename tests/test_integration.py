import pytest
import os
import tempfile
import gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv

from legal_dialogue_rl.environment import LegalDialogueEnv
from legal_dialogue_rl.wrappers import FlattenActionWrapper
from legal_dialogue_rl.storage import S3PolicyStorage
from legal_dialogue_rl.offline_dataset import CurriculumScheduler


class TestIntegration:
    """Integration tests for the complete training pipeline."""
    
    def test_environment_with_sb3_ppo(self):
        """Test that environment works with Stable-Baselines3 PPO."""
        env = LegalDialogueEnv()
        env = FlattenActionWrapper(env)
        
        env = DummyVecEnv([lambda: env])
        
        model = PPO("MlpPolicy", env, verbose=0)
        
        model.learn(total_timesteps=100)
        
        obs = env.reset()
        action, _states = model.predict(obs)
        
        assert action is not None
    
    def test_full_training_pipeline(self):
        """Test complete training pipeline with saving and loading."""
        def make_env():
            env = gym.make('LegalDialogue-v0')
            env = FlattenActionWrapper(env)
            return env
        
        env = DummyVecEnv([make_env])
        
        model = PPO("MlpPolicy", env, verbose=0)
        model.learn(total_timesteps=200)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = os.path.join(tmpdir, 'test_model.zip')
            model.save(model_path)
            
            assert os.path.exists(model_path)
            
            loaded_model = PPO.load(model_path)
            
            test_env = make_env()
            obs, _ = test_env.reset()
            
            action, _states = loaded_model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = test_env.step(action)
            
            assert obs is not None
            assert isinstance(reward, (int, float))
    
    def test_training_with_storage(self):
        """Test training with S3 storage integration."""
        def make_env():
            env = gym.make('LegalDialogue-v0')
            env = FlattenActionWrapper(env)
            return env
        
        env = DummyVecEnv([make_env])
        
        model = PPO("MlpPolicy", env, verbose=0)
        model.learn(total_timesteps=100)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = os.path.join(tmpdir, 'ppo_integration_test.zip')
            model.save(model_path)
            
            with S3PolicyStorage(use_mock=True) as storage:
                s3_key = storage.save_policy(
                    model_path,
                    'integration_test_policy',
                    metadata={'algorithm': 'PPO', 'timesteps': 100}
                )
                
                assert s3_key is not None
                
                policies = storage.list_policies()
                policy_names = [p['name'] for p in policies]
                assert 'integration_test_policy' in policy_names
                
                downloaded_path = storage.load_policy('integration_test_policy')
                assert os.path.exists(downloaded_path)
                
                loaded_model = PPO.load(downloaded_path)
                test_env = make_env()
                obs, _ = test_env.reset()
                action, _states = loaded_model.predict(obs)
                
                assert action is not None
                
                os.remove(downloaded_path)
    
    def test_curriculum_with_training(self):
        """Test curriculum learning integration."""
        curriculum = CurriculumScheduler.create_default_curriculum()
        
        assert curriculum.get_current_stage()['name'] == 'simple_tasks'
        
        for _ in range(10000):
            curriculum.step()
        
        assert curriculum.get_current_stage()['name'] == 'medium_tasks'
        
        for _ in range(10000):
            curriculum.step()
        
        assert curriculum.get_current_stage()['name'] == 'complex_tasks'
        
        assert curriculum.get_progress() == 1.0
    
    def test_episode_rollout(self):
        """Test complete episode rollout with trained policy."""
        def make_env():
            env = gym.make('LegalDialogue-v0')
            env = FlattenActionWrapper(env)
            return env
        
        env = DummyVecEnv([make_env])
        
        model = PPO("MlpPolicy", env, verbose=0)
        model.learn(total_timesteps=500)
        
        test_env = make_env()
        obs, info = test_env.reset(seed=42)
        
        total_reward = 0
        steps = 0
        
        while steps < 100:
            action, _states = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = test_env.step(action)
            
            total_reward += reward
            steps += 1
            
            if terminated or truncated:
                break
        
        assert steps > 0
        assert isinstance(total_reward, (int, float))
    
    def test_environment_registration(self):
        """Test that environment is properly registered with Gymnasium."""
        env = gym.make('LegalDialogue-v0')
        assert isinstance(env.unwrapped, LegalDialogueEnv)
        
        obs, info = env.reset()
        assert env.observation_space.contains(obs)
        
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        
        assert env.observation_space.contains(obs)
    
    def test_multiple_parallel_environments(self):
        """Test running multiple parallel environments."""
        def make_env():
            env = gym.make('LegalDialogue-v0')
            env = FlattenActionWrapper(env)
            return env
        
        n_envs = 4
        env = DummyVecEnv([make_env for _ in range(n_envs)])
        
        obs = env.reset()
        assert obs.shape[0] == n_envs
        
        for _ in range(10):
            actions = [env.action_space.sample() for _ in range(n_envs)]
            obs, rewards, dones, infos = env.step(actions)
            
            assert obs.shape[0] == n_envs
            assert len(rewards) == n_envs
