import os
import argparse
import yaml
from datetime import datetime
from typing import Dict, Any

import gymnasium as gym
import numpy as np
from stable_baselines3 import PPO, SAC
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from stable_baselines3.common.callbacks import EvalCallback, CheckpointCallback
from stable_baselines3.common.monitor import Monitor

from legal_dialogue_rl.environment import LegalDialogueEnv
from legal_dialogue_rl.offline_dataset import OfflineDatasetAdapter, CurriculumScheduler
from legal_dialogue_rl.storage import S3PolicyStorage
from legal_dialogue_rl.wrappers import FlattenActionWrapper


def create_env(config: Dict[str, Any]) -> gym.Env:
    """Create and wrap the legal dialogue environment."""
    env = LegalDialogueEnv(
        context_dim=config.get('context_dim', 64),
        profile_dim=config.get('profile_dim', 16),
        max_steps=config.get('max_steps', 100),
        compliance_penalty=config.get('compliance_penalty', -10.0),
        task_completion_bonus=config.get('task_completion_bonus', 20.0),
    )
    
    env = FlattenActionWrapper(env)
    env = Monitor(env)
    
    return env


def setup_offline_data(config: Dict[str, Any]) -> OfflineDatasetAdapter:
    """Setup offline dataset for pre-training or offline RL."""
    env = create_env(config)
    obs_dim = env.observation_space.shape[0]
    action_dim = 2  # template and strategy
    
    dataset = OfflineDatasetAdapter(
        observation_dim=obs_dim,
        action_dim=action_dim,
        max_buffer_size=config.get('offline_buffer_size', 100000)
    )
    
    if config.get('generate_synthetic_offline_data', False):
        num_trajectories = config.get('num_synthetic_trajectories', 100)
        trajectory_length = config.get('synthetic_trajectory_length', 50)
        dataset.generate_synthetic_data(num_trajectories, trajectory_length)
        print(f"Generated {num_trajectories} synthetic trajectories")
        print(f"Dataset statistics: {dataset.get_statistics()}")
    
    return dataset


def train_ppo(
    config: Dict[str, Any],
    save_dir: str,
    storage: S3PolicyStorage,
    use_curriculum: bool = False
) -> PPO:
    """Train PPO agent on legal dialogue environment."""
    print("=" * 60)
    print("Training PPO Agent")
    print("=" * 60)
    
    env = DummyVecEnv([lambda: create_env(config)])
    env = VecNormalize(env, norm_obs=True, norm_reward=True)
    
    eval_env = DummyVecEnv([lambda: create_env(config)])
    eval_env = VecNormalize(eval_env, norm_obs=True, norm_reward=True, training=False)
    
    curriculum = None
    if use_curriculum:
        curriculum = CurriculumScheduler.create_default_curriculum()
        print(f"Using curriculum learning with {len(curriculum.stages)} stages")
    
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=config.get('ppo_learning_rate', 3e-4),
        n_steps=config.get('ppo_n_steps', 2048),
        batch_size=config.get('ppo_batch_size', 64),
        n_epochs=config.get('ppo_n_epochs', 10),
        gamma=config.get('gamma', 0.99),
        gae_lambda=config.get('gae_lambda', 0.95),
        clip_range=config.get('ppo_clip_range', 0.2),
        ent_coef=config.get('ppo_ent_coef', 0.01),
        verbose=1,
        tensorboard_log=os.path.join(save_dir, 'tensorboard')
    )
    
    checkpoint_callback = CheckpointCallback(
        save_freq=config.get('checkpoint_freq', 10000),
        save_path=os.path.join(save_dir, 'checkpoints'),
        name_prefix='ppo_model'
    )
    
    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=os.path.join(save_dir, 'best_model'),
        log_path=os.path.join(save_dir, 'eval_logs'),
        eval_freq=config.get('eval_freq', 5000),
        n_eval_episodes=config.get('n_eval_episodes', 5),
        deterministic=True
    )
    
    total_timesteps = config.get('total_timesteps', 100000)
    model.learn(
        total_timesteps=total_timesteps,
        callback=[checkpoint_callback, eval_callback],
        progress_bar=False
    )
    
    model_path = os.path.join(save_dir, 'ppo_final_model.zip')
    model.save(model_path)
    
    env.save(os.path.join(save_dir, 'vec_normalize.pkl'))
    
    metadata = {
        'algorithm': 'PPO',
        'total_timesteps': total_timesteps,
        'config': config,
        'timestamp': datetime.now().isoformat()
    }
    storage.save_policy(model_path, 'ppo_final_model', metadata)
    
    print(f"PPO training completed. Model saved to {model_path}")
    
    return model


def train_sac(
    config: Dict[str, Any],
    save_dir: str,
    storage: S3PolicyStorage,
    use_curriculum: bool = False
) -> SAC:
    """Train SAC agent on legal dialogue environment."""
    print("=" * 60)
    print("Training SAC Agent")
    print("=" * 60)
    
    env = DummyVecEnv([lambda: create_env(config)])
    env = VecNormalize(env, norm_obs=True, norm_reward=True)
    
    eval_env = DummyVecEnv([lambda: create_env(config)])
    eval_env = VecNormalize(eval_env, norm_obs=True, norm_reward=True, training=False)
    
    curriculum = None
    if use_curriculum:
        curriculum = CurriculumScheduler.create_default_curriculum()
        print(f"Using curriculum learning with {len(curriculum.stages)} stages")
    
    model = SAC(
        "MlpPolicy",
        env,
        learning_rate=config.get('sac_learning_rate', 3e-4),
        buffer_size=config.get('sac_buffer_size', 100000),
        learning_starts=config.get('sac_learning_starts', 1000),
        batch_size=config.get('sac_batch_size', 256),
        tau=config.get('sac_tau', 0.005),
        gamma=config.get('gamma', 0.99),
        train_freq=config.get('sac_train_freq', 1),
        gradient_steps=config.get('sac_gradient_steps', 1),
        ent_coef='auto',
        verbose=1,
        tensorboard_log=os.path.join(save_dir, 'tensorboard')
    )
    
    checkpoint_callback = CheckpointCallback(
        save_freq=config.get('checkpoint_freq', 10000),
        save_path=os.path.join(save_dir, 'checkpoints'),
        name_prefix='sac_model'
    )
    
    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=os.path.join(save_dir, 'best_model'),
        log_path=os.path.join(save_dir, 'eval_logs'),
        eval_freq=config.get('eval_freq', 5000),
        n_eval_episodes=config.get('n_eval_episodes', 5),
        deterministic=True
    )
    
    total_timesteps = config.get('total_timesteps', 100000)
    model.learn(
        total_timesteps=total_timesteps,
        callback=[checkpoint_callback, eval_callback],
        progress_bar=False
    )
    
    model_path = os.path.join(save_dir, 'sac_final_model.zip')
    model.save(model_path)
    
    env.save(os.path.join(save_dir, 'vec_normalize.pkl'))
    
    metadata = {
        'algorithm': 'SAC',
        'total_timesteps': total_timesteps,
        'config': config,
        'timestamp': datetime.now().isoformat()
    }
    storage.save_policy(model_path, 'sac_final_model', metadata)
    
    print(f"SAC training completed. Model saved to {model_path}")
    
    return model


def main():
    parser = argparse.ArgumentParser(description='Train RL agent for legal dialogue')
    parser.add_argument('--config', type=str, default='config/train_config.yaml',
                       help='Path to training configuration file')
    parser.add_argument('--algorithm', type=str, choices=['ppo', 'sac', 'both'], default='both',
                       help='Algorithm to train')
    parser.add_argument('--output-dir', type=str, default='models',
                       help='Directory to save models')
    parser.add_argument('--curriculum', action='store_true',
                       help='Use curriculum learning')
    parser.add_argument('--use-real-s3', action='store_true',
                       help='Use real S3 instead of mock')
    
    args = parser.parse_args()
    
    if os.path.exists(args.config):
        with open(args.config, 'r') as f:
            config = yaml.safe_load(f)
    else:
        print(f"Config file {args.config} not found, using default configuration")
        config = {
            'context_dim': 64,
            'profile_dim': 16,
            'max_steps': 100,
            'total_timesteps': 100000,
            'checkpoint_freq': 10000,
            'eval_freq': 5000,
        }
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    save_dir = os.path.join(args.output_dir, f'run_{timestamp}')
    os.makedirs(save_dir, exist_ok=True)
    
    with open(os.path.join(save_dir, 'config.yaml'), 'w') as f:
        yaml.dump(config, f)
    
    with S3PolicyStorage(use_mock=not args.use_real_s3) as storage:
        if config.get('use_offline_data', False):
            offline_dataset = setup_offline_data(config)
            print(f"Offline dataset loaded with {len(offline_dataset)} transitions")
        
        if args.algorithm in ['ppo', 'both']:
            train_ppo(config, save_dir, storage, use_curriculum=args.curriculum)
        
        if args.algorithm in ['sac', 'both']:
            train_sac(config, save_dir, storage, use_curriculum=args.curriculum)
        
        storage.save_training_run(save_dir, f'run_{timestamp}')
        print(f"\nTraining artifacts saved to S3 and local directory: {save_dir}")
        
        policies = storage.list_policies()
        print(f"\nAvailable policies in storage: {len(policies)}")
        for policy in policies:
            print(f"  - {policy['name']} (size: {policy['size']} bytes)")


if __name__ == '__main__':
    main()
