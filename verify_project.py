#!/usr/bin/env python
"""
Verification script to check all project components are working correctly.
"""

import sys
import os

def print_section(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def check_imports():
    print_section("Checking Imports")
    try:
        import gymnasium
        print("✓ gymnasium")
        import numpy
        print("✓ numpy")
        import stable_baselines3
        print("✓ stable-baselines3")
        import torch
        print("✓ torch")
        import yaml
        print("✓ pyyaml")
        import boto3
        print("✓ boto3")
        import moto
        print("✓ moto")
        import pytest
        print("✓ pytest")
        import legal_dialogue_rl
        print("✓ legal_dialogue_rl")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def check_environment():
    print_section("Checking Environment")
    try:
        import gymnasium as gym
        env = gym.make('LegalDialogue-v0')
        print("✓ Environment registered with Gymnasium")
        
        obs, info = env.reset(seed=42)
        print(f"✓ Environment reset successful (obs shape: {obs.shape})")
        
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        print(f"✓ Environment step successful (reward: {reward:.2f})")
        
        return True
    except Exception as e:
        print(f"✗ Environment error: {e}")
        return False

def check_wrappers():
    print_section("Checking Wrappers")
    try:
        from legal_dialogue_rl.environment import LegalDialogueEnv
        from legal_dialogue_rl.wrappers import FlattenActionWrapper
        
        env = LegalDialogueEnv()
        wrapped_env = FlattenActionWrapper(env)
        print(f"✓ FlattenActionWrapper (action space: {wrapped_env.action_space})")
        
        from legal_dialogue_rl.wrappers import SafetyConstraintWrapper
        safe_env = SafetyConstraintWrapper(env)
        print("✓ SafetyConstraintWrapper")
        
        from legal_dialogue_rl.wrappers import RewardShapingWrapper
        shaped_env = RewardShapingWrapper(env)
        print("✓ RewardShapingWrapper")
        
        return True
    except Exception as e:
        print(f"✗ Wrapper error: {e}")
        return False

def check_offline_dataset():
    print_section("Checking Offline Dataset")
    try:
        from legal_dialogue_rl.offline_dataset import OfflineDatasetAdapter
        
        dataset = OfflineDatasetAdapter(observation_dim=89, action_dim=2)
        dataset.generate_synthetic_data(num_trajectories=5, trajectory_length=20)
        print(f"✓ OfflineDatasetAdapter (size: {len(dataset)})")
        
        stats = dataset.get_statistics()
        print(f"✓ Dataset statistics: mean_reward={stats['mean_reward']:.2f}")
        
        from legal_dialogue_rl.offline_dataset import CurriculumScheduler
        curriculum = CurriculumScheduler.create_default_curriculum()
        print(f"✓ CurriculumScheduler ({len(curriculum.stages)} stages)")
        
        return True
    except Exception as e:
        print(f"✗ Offline dataset error: {e}")
        return False

def check_storage():
    print_section("Checking S3 Storage")
    try:
        from legal_dialogue_rl.storage import S3PolicyStorage
        import tempfile
        
        with S3PolicyStorage(use_mock=True) as storage:
            print("✓ S3PolicyStorage created with mock")
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.zip', delete=False) as f:
                f.write('test data')
                temp_path = f.name
            
            try:
                storage.save_policy(temp_path, 'test_policy')
                print("✓ Policy saved to S3")
                
                policies = storage.list_policies()
                print(f"✓ Policies listed (count: {len(policies)})")
                
                os.remove(temp_path)
            except Exception as e:
                os.remove(temp_path)
                raise e
        
        return True
    except Exception as e:
        print(f"✗ Storage error: {e}")
        return False

def check_training():
    print_section("Checking Training Components")
    try:
        import gymnasium as gym
        from stable_baselines3 import PPO
        from stable_baselines3.common.vec_env import DummyVecEnv
        from legal_dialogue_rl.wrappers import FlattenActionWrapper
        
        def make_env():
            env = gym.make('LegalDialogue-v0')
            env = FlattenActionWrapper(env)
            return env
        
        env = DummyVecEnv([make_env])
        print("✓ Vectorized environment created")
        
        model = PPO("MlpPolicy", env, verbose=0)
        print("✓ PPO model created")
        
        model.learn(total_timesteps=100, progress_bar=False)
        print("✓ Quick training run completed")
        
        return True
    except Exception as e:
        print(f"✗ Training error: {e}")
        return False

def check_tests():
    print_section("Checking Tests")
    try:
        import subprocess
        result = subprocess.run(
            ['python', '-m', 'pytest', 'tests/', '-q', '--tb=no'],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            summary = [l for l in lines if 'passed' in l]
            if summary:
                print(f"✓ {summary[-1]}")
            else:
                print("✓ All tests passed")
            return True
        else:
            print(f"✗ Some tests failed")
            print(result.stdout)
            return False
    except Exception as e:
        print(f"✗ Test error: {e}")
        return False

def check_documentation():
    print_section("Checking Documentation")
    required_files = [
        'README.md',
        'SAFETY.md',
        'TRAINING.md',
        'ACCEPTANCE.md',
    ]
    
    all_present = True
    for filename in required_files:
        if os.path.exists(filename):
            size = os.path.getsize(filename)
            print(f"✓ {filename} ({size:,} bytes)")
        else:
            print(f"✗ {filename} missing")
            all_present = False
    
    return all_present

def check_examples():
    print_section("Checking Examples")
    example_files = [
        'examples/demo_environment.py',
        'examples/quick_train.py',
    ]
    
    all_present = True
    for filename in example_files:
        if os.path.exists(filename):
            print(f"✓ {filename}")
        else:
            print(f"✗ {filename} missing")
            all_present = False
    
    return all_present

def check_config():
    print_section("Checking Configuration")
    config_files = [
        'config/train_config.yaml',
        'config/test_config.yaml',
    ]
    
    all_present = True
    for filename in config_files:
        if os.path.exists(filename):
            print(f"✓ {filename}")
        else:
            print(f"✗ {filename} missing")
            all_present = False
    
    return all_present

def main():
    print("\n" + "=" * 60)
    print("  LEGAL DIALOGUE RL PROJECT VERIFICATION")
    print("=" * 60)
    
    checks = [
        ("Imports", check_imports),
        ("Environment", check_environment),
        ("Wrappers", check_wrappers),
        ("Offline Dataset", check_offline_dataset),
        ("S3 Storage", check_storage),
        ("Training", check_training),
        ("Tests", check_tests),
        ("Documentation", check_documentation),
        ("Examples", check_examples),
        ("Configuration", check_config),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ {name} check failed with exception: {e}")
            results.append((name, False))
    
    print_section("SUMMARY")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n🎉 ALL CHECKS PASSED! Project is ready.")
        return 0
    else:
        print(f"\n⚠ {total - passed} check(s) failed. Please review.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
