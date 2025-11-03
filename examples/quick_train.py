"""
Quick training script for demonstration purposes.
Trains a PPO agent for a small number of timesteps.
"""

import os
import gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv

import legal_dialogue_rl
from legal_dialogue_rl.wrappers import FlattenActionWrapper
from legal_dialogue_rl.storage import S3PolicyStorage


def make_env():
    """Create and wrap the environment."""
    env = gym.make('LegalDialogue-v0')
    env = FlattenActionWrapper(env)
    return env


def main():
    print("=" * 60)
    print("Quick Training Demo - PPO on Legal Dialogue Environment")
    print("=" * 60)
    
    # Create vectorized environment
    env = DummyVecEnv([make_env])
    
    print("\nEnvironment created successfully!")
    print(f"Observation space: {env.observation_space}")
    print(f"Action space: {env.action_space}")
    
    # Create PPO model
    print("\nCreating PPO model...")
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=3e-4,
        n_steps=512,
        batch_size=64,
        n_epochs=5,
        verbose=1
    )
    
    # Train for a small number of timesteps
    print("\nTraining for 5000 timesteps...")
    model.learn(total_timesteps=5000, progress_bar=True)
    
    # Save model
    os.makedirs('models', exist_ok=True)
    model_path = 'models/ppo_quick_demo.zip'
    model.save(model_path)
    print(f"\nModel saved to: {model_path}")
    
    # Save to S3 mock
    print("\nSaving to S3 (mock)...")
    with S3PolicyStorage(use_mock=True) as storage:
        storage.save_policy(
            model_path,
            'ppo_quick_demo',
            metadata={'timesteps': 5000, 'algorithm': 'PPO'}
        )
        
        policies = storage.list_policies()
        print(f"Policies in storage: {len(policies)}")
        for policy in policies:
            print(f"  - {policy['name']}")
    
    # Test the trained model
    print("\n" + "=" * 60)
    print("Testing trained model...")
    print("=" * 60)
    
    test_env = make_env()
    obs, info = test_env.reset()
    
    total_reward = 0
    for step in range(20):
        action, _states = model.predict(obs, deterministic=True)
        obs, reward, terminated, truncated, info = test_env.step(action)
        total_reward += reward
        
        print(f"Step {step + 1}: reward={reward:.2f}, template={info.get('template', 'N/A')}")
        
        if terminated or truncated:
            break
    
    print(f"\nTotal reward over episode: {total_reward:.2f}")
    print("\n" + "=" * 60)
    print("Quick training demo complete!")
    print("=" * 60)


if __name__ == '__main__':
    main()
