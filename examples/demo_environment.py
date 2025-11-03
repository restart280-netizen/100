"""
Demo script showing basic usage of the Legal Dialogue RL environment.
"""

import gymnasium as gym
import numpy as np

# Import to register the environment
import legal_dialogue_rl


def run_random_episode(render=True):
    """Run a single episode with random actions."""
    env = gym.make('LegalDialogue-v0')
    
    obs, info = env.reset(seed=42)
    print("=" * 60)
    print("Starting Legal Dialogue Episode")
    print("=" * 60)
    print(f"Task: {info['task']}")
    print(f"Initial observation shape: {obs.shape}")
    print()
    
    total_reward = 0
    step = 0
    
    while True:
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        
        total_reward += reward
        step += 1
        
        if render:
            print(f"Step {step}:")
            print(f"  Template: {info['template']}")
            print(f"  Strategy: {info['strategy']}")
            print(f"  Reward: {reward:.2f}")
            print(f"  Compliance Violation: {info['compliance_violation']}")
            print(f"  Task Completed: {info['task_completed']}")
            print(f"  Cumulative Reward: {total_reward:.2f}")
            print()
        
        if terminated or truncated:
            break
    
    print("=" * 60)
    print("Episode Complete")
    print("=" * 60)
    print(f"Total Steps: {step}")
    print(f"Total Reward: {total_reward:.2f}")
    print(f"Terminated: {terminated}")
    print(f"Truncated: {truncated}")
    
    if terminated and info['task_completed']:
        print("✓ Task completed successfully!")
    elif terminated and info['compliance_violation']:
        print("✗ Episode ended due to compliance violation")
    elif truncated:
        print("⚠ Episode truncated (max steps reached)")
    
    return total_reward


def demonstrate_wrappers():
    """Demonstrate environment wrappers."""
    from legal_dialogue_rl.wrappers import FlattenActionWrapper
    from legal_dialogue_rl.environment import LegalDialogueEnv
    
    print("\n" + "=" * 60)
    print("Demonstrating Environment Wrappers")
    print("=" * 60)
    
    env = LegalDialogueEnv()
    print(f"Original action space: {env.action_space}")
    
    wrapped_env = FlattenActionWrapper(env)
    print(f"Flattened action space: {wrapped_env.action_space}")
    print(f"Total discrete actions: {wrapped_env.action_space.n}")
    
    obs, info = wrapped_env.reset(seed=42)
    
    flat_action = 10
    print(f"\nFlat action: {flat_action}")
    multi_action = wrapped_env.action(flat_action)
    print(f"Converted to multi-action: {multi_action}")
    
    obs, reward, terminated, truncated, info = wrapped_env.step(flat_action)
    print(f"Step completed successfully!")


def demonstrate_offline_dataset():
    """Demonstrate offline dataset functionality."""
    from legal_dialogue_rl.offline_dataset import OfflineDatasetAdapter
    
    print("\n" + "=" * 60)
    print("Demonstrating Offline Dataset")
    print("=" * 60)
    
    dataset = OfflineDatasetAdapter(observation_dim=89, action_dim=2)
    print(f"Initial dataset size: {len(dataset)}")
    
    dataset.generate_synthetic_data(num_trajectories=10, trajectory_length=30)
    print(f"After synthetic data generation: {len(dataset)}")
    
    stats = dataset.get_statistics()
    print("\nDataset Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value:.4f}")
    
    batch = dataset.sample_batch(batch_size=16)
    print(f"\nSampled batch shapes:")
    for key, value in batch.items():
        print(f"  {key}: {value.shape}")


def demonstrate_curriculum():
    """Demonstrate curriculum learning scheduler."""
    from legal_dialogue_rl.offline_dataset import CurriculumScheduler
    
    print("\n" + "=" * 60)
    print("Demonstrating Curriculum Learning")
    print("=" * 60)
    
    curriculum = CurriculumScheduler.create_default_curriculum()
    print(f"Number of curriculum stages: {len(curriculum.stages)}")
    
    for i, stage in enumerate(curriculum.stages):
        print(f"\nStage {i + 1}: {stage['name']}")
        print(f"  Max steps: {stage['max_steps']}")
        print(f"  Task types: {stage['task_types']}")
        print(f"  Compliance penalty: {stage['compliance_penalty']}")
    
    print(f"\nCurrent stage: {curriculum.get_current_stage()['name']}")
    print(f"Progress: {curriculum.get_progress():.1%}")


def demonstrate_s3_storage():
    """Demonstrate S3 storage (with mock)."""
    from legal_dialogue_rl.storage import S3PolicyStorage
    import tempfile
    import os
    
    print("\n" + "=" * 60)
    print("Demonstrating S3 Policy Storage (Mock)")
    print("=" * 60)
    
    with S3PolicyStorage(use_mock=True) as storage:
        print(f"Bucket: {storage.bucket_name}")
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.zip', delete=False) as f:
            f.write('Mock model data for demonstration')
            temp_path = f.name
        
        try:
            print("\nSaving policy...")
            s3_key = storage.save_policy(
                temp_path,
                'demo_policy',
                metadata={'algorithm': 'PPO', 'timesteps': 10000}
            )
            print(f"Policy saved to S3 key: {s3_key}")
            
            print("\nListing policies...")
            policies = storage.list_policies()
            for policy in policies:
                print(f"  - {policy['name']} ({policy['size']} bytes)")
            
            print("\nLoading policy...")
            downloaded_path = storage.load_policy('demo_policy')
            print(f"Policy downloaded to: {downloaded_path}")
            
            os.remove(downloaded_path)
        finally:
            os.remove(temp_path)


def main():
    """Run all demonstrations."""
    print("Legal Dialogue RL Environment Demo")
    print("=" * 60)
    
    # Run random episode
    run_random_episode(render=True)
    
    # Demonstrate wrappers
    demonstrate_wrappers()
    
    # Demonstrate offline dataset
    demonstrate_offline_dataset()
    
    # Demonstrate curriculum
    demonstrate_curriculum()
    
    # Demonstrate S3 storage
    demonstrate_s3_storage()
    
    print("\n" + "=" * 60)
    print("Demo Complete!")
    print("=" * 60)


if __name__ == '__main__':
    main()
