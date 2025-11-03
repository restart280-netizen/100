# Training Guide

This guide explains how to train RL agents on the Legal Dialogue environment.

## Quick Start

### Basic Training

Train both PPO and SAC agents with default settings:

```bash
python -m legal_dialogue_rl.train \
    --algorithm both \
    --output-dir models \
    --config config/train_config.yaml
```

### Train Only PPO

```bash
python -m legal_dialogue_rl.train \
    --algorithm ppo \
    --output-dir models/ppo_run
```

### Train Only SAC

```bash
python -m legal_dialogue_rl.train \
    --algorithm sac \
    --output-dir models/sac_run
```

### Train with Curriculum Learning

```bash
python -m legal_dialogue_rl.train \
    --algorithm ppo \
    --curriculum \
    --output-dir models/curriculum_run
```

## Configuration

### Configuration File Structure

Edit `config/train_config.yaml`:

```yaml
# Environment Configuration
context_dim: 64              # Dimension of context embeddings
profile_dim: 16              # Dimension of user profile features
max_steps: 100               # Maximum steps per episode
compliance_penalty: -10.0    # Penalty for compliance violations
task_completion_bonus: 20.0  # Reward for completing tasks

# Training Configuration
total_timesteps: 100000      # Total training steps
checkpoint_freq: 10000       # Save checkpoint every N steps
eval_freq: 5000              # Evaluate policy every N steps
n_eval_episodes: 5           # Number of episodes for evaluation

# PPO Hyperparameters
ppo_learning_rate: 0.0003
ppo_n_steps: 2048           # Steps per update
ppo_batch_size: 64
ppo_n_epochs: 10            # Optimization epochs per update
ppo_clip_range: 0.2
ppo_ent_coef: 0.01          # Entropy coefficient

# SAC Hyperparameters
sac_learning_rate: 0.0003
sac_buffer_size: 100000     # Replay buffer size
sac_learning_starts: 1000   # Steps before learning starts
sac_batch_size: 256
sac_tau: 0.005              # Soft update coefficient
sac_train_freq: 1
sac_gradient_steps: 1

# General RL Parameters
gamma: 0.99                 # Discount factor
gae_lambda: 0.95           # GAE lambda (PPO only)

# Offline Data
use_offline_data: true
generate_synthetic_offline_data: true
num_synthetic_trajectories: 100
synthetic_trajectory_length: 50
offline_buffer_size: 100000
```

### Hyperparameter Tuning

#### For Faster Training (Less Data)

```yaml
total_timesteps: 50000
ppo_n_steps: 1024
ppo_batch_size: 128
sac_buffer_size: 50000
```

#### For Better Performance (More Data)

```yaml
total_timesteps: 500000
ppo_n_steps: 4096
ppo_batch_size: 256
ppo_n_epochs: 15
sac_buffer_size: 1000000
```

#### For More Exploration

```yaml
ppo_ent_coef: 0.05          # Higher entropy
sac_learning_starts: 5000   # More random exploration
```

#### For Stricter Compliance

```yaml
compliance_penalty: -50.0   # Harsher penalties
max_steps: 50               # Shorter episodes
```

## Command-Line Arguments

```bash
python -m legal_dialogue_rl.train [OPTIONS]
```

### Options

- `--config PATH`: Path to YAML configuration file (default: `config/train_config.yaml`)
- `--algorithm {ppo,sac,both}`: Which algorithm(s) to train (default: `both`)
- `--output-dir DIR`: Directory for saving models and logs (default: `models`)
- `--curriculum`: Enable curriculum learning
- `--use-real-s3`: Use real S3 instead of mock (requires AWS credentials)

### Examples

```bash
# Quick test run
python -m legal_dialogue_rl.train \
    --config config/test_config.yaml \
    --algorithm ppo \
    --output-dir quick_test

# Production training with curriculum
python -m legal_dialogue_rl.train \
    --config config/train_config.yaml \
    --algorithm both \
    --curriculum \
    --output-dir production_models

# Real S3 storage
python -m legal_dialogue_rl.train \
    --algorithm ppo \
    --use-real-s3 \
    --output-dir s3_models
```

## Output Structure

After training, the output directory contains:

```
models/run_20240315_123456/
├── config.yaml              # Copy of training configuration
├── checkpoints/             # Periodic model checkpoints
│   ├── ppo_model_10000_steps.zip
│   ├── ppo_model_20000_steps.zip
│   └── ...
├── best_model/              # Best performing model
│   └── best_model.zip
├── eval_logs/               # Evaluation metrics
│   ├── evaluations.npz
│   └── evaluations.txt
├── tensorboard/             # TensorBoard logs
│   └── PPO_1/
├── ppo_final_model.zip      # Final trained model
└── vec_normalize.pkl        # Environment normalization stats
```

## Monitoring Training

### TensorBoard

View training progress in real-time:

```bash
tensorboard --logdir models/run_20240315_123456/tensorboard
```

Open browser to `http://localhost:6006`

### Key Metrics to Monitor

1. **Episode Reward Mean** (`rollout/ep_rew_mean`): 
   - Should increase over time
   - Target: > 50 for good performance

2. **Episode Length Mean** (`rollout/ep_len_mean`):
   - Should stabilize or decrease (more efficient)
   - Target: 10-30 steps for task completion

3. **Compliance Violations**:
   - Monitor in episode info
   - Target: < 5% of episodes

4. **Value Loss** (`train/value_loss`):
   - Should decrease over time
   - Indicates learning progress

5. **Policy Gradient Loss** (`train/policy_gradient_loss`):
   - Should stabilize
   - Large fluctuations indicate instability

### Training Logs

Check training progress in the output:

```bash
tail -f models/run_*/tensorboard/*/events.out.tfevents.*
```

## Loading Trained Models

### From Local Storage

```python
from stable_baselines3 import PPO
import gymnasium as gym
from legal_dialogue_rl.wrappers import FlattenActionWrapper

# Load model
model = PPO.load('models/run_20240315_123456/ppo_final_model.zip')

# Create environment
env = gym.make('LegalDialogue-v0')
env = FlattenActionWrapper(env)

# Use model
obs, info = env.reset()
action, _states = model.predict(obs, deterministic=True)
obs, reward, terminated, truncated, info = env.step(action)
```

### From S3 Storage

```python
from stable_baselines3 import PPO
from legal_dialogue_rl.storage import S3PolicyStorage

# Load from S3
with S3PolicyStorage(use_mock=False) as storage:
    model_path = storage.load_policy('ppo_final_model')
    model = PPO.load(model_path)
```

## Curriculum Learning

Curriculum learning progressively increases task difficulty during training.

### Default Curriculum Stages

1. **Simple Tasks** (0-10K steps):
   - Limited tasks: contract_analysis, compliance_review
   - Max 20 steps per episode
   - Lower compliance penalties (-5.0)

2. **Medium Tasks** (10K-20K steps):
   - Added task: legal_research
   - Max 50 steps per episode
   - Standard penalties (-10.0)

3. **Complex Tasks** (20K+ steps):
   - All task types
   - Full episodes (100 steps)
   - Full penalties (-10.0)

### Custom Curriculum

Create custom curriculum in your training script:

```python
from legal_dialogue_rl.offline_dataset import CurriculumScheduler

stages = [
    {
        'name': 'beginner',
        'max_steps': 30,
        'task_types': ['contract_analysis'],
        'compliance_penalty': -5.0,
    },
    {
        'name': 'advanced',
        'max_steps': 100,
        'task_types': None,  # All tasks
        'compliance_penalty': -20.0,
    }
]

curriculum = CurriculumScheduler(stages, transitions_per_stage=15000)
```

## Offline Dataset Training

### Using Logged Interactions

```python
from legal_dialogue_rl.offline_dataset import OfflineDatasetAdapter

dataset = OfflineDatasetAdapter(observation_dim=89, action_dim=2)

# Add real logged interactions
for episode in logged_episodes:
    dataset.add_trajectory(
        observations=episode['observations'],
        actions=episode['actions'],
        rewards=episode['rewards'],
        dones=episode['dones']
    )

print(f"Dataset size: {len(dataset)}")
print(f"Statistics: {dataset.get_statistics()}")
```

### Behavior Cloning Pre-training

Use offline data for initial policy:

```python
from stable_baselines3 import PPO

# Pre-train on offline data
# (Implement BC loss or use offline RL algorithm)

# Then continue with online RL
model = PPO.load('pretrained_bc_model.zip')
model.set_env(env)
model.learn(total_timesteps=100000)
```

## Troubleshooting

### Training Unstable

**Symptoms**: Reward fluctuates wildly, policy doesn't improve

**Solutions**:
- Reduce learning rate: `ppo_learning_rate: 0.0001`
- Increase batch size: `ppo_batch_size: 128`
- Reduce entropy coefficient: `ppo_ent_coef: 0.005`
- Use curriculum learning

### Low Rewards

**Symptoms**: Average reward stays negative or near zero

**Solutions**:
- Check environment reward structure
- Increase task completion bonus
- Reduce compliance penalty initially
- Use reward shaping wrappers
- Verify environment is solvable

### High Compliance Violations

**Symptoms**: Many episodes end with violations

**Solutions**:
- Increase compliance penalty
- Add safety constraint wrapper
- Use behavior cloning on safe demonstrations
- Adjust template-strategy combinations

### Slow Training

**Symptoms**: Training takes too long

**Solutions**:
- Reduce `total_timesteps`
- Use fewer evaluation episodes
- Reduce `checkpoint_freq`
- Use GPU acceleration (if available)
- Reduce `ppo_n_steps` or buffer size

### Out of Memory

**Symptoms**: Training crashes with OOM error

**Solutions**:
- Reduce `ppo_batch_size` or `sac_buffer_size`
- Reduce `ppo_n_steps`
- Use smaller neural network architecture
- Reduce number of parallel environments

## Best Practices

1. **Start Small**: Begin with short training runs (5-10K steps) to validate setup
2. **Monitor Compliance**: Track violation rates throughout training
3. **Use Curriculum**: Especially for complex environments
4. **Save Checkpoints**: Regular checkpoints enable recovery from issues
5. **Version Control**: Track configurations and model versions
6. **Evaluate Thoroughly**: Test on diverse scenarios before deployment
7. **Document Results**: Keep logs of hyperparameters and outcomes
8. **Iterate**: Adjust based on performance metrics and compliance rates

## Performance Benchmarks

Expected performance on default configuration:

| Metric | Target | Good | Excellent |
|--------|--------|------|-----------|
| Mean Episode Reward | > 20 | > 50 | > 80 |
| Mean Episode Length | < 50 | < 30 | < 20 |
| Compliance Violation Rate | < 10% | < 5% | < 1% |
| Task Completion Rate | > 30% | > 50% | > 70% |
| Training Time (100K steps) | < 30 min | < 15 min | < 10 min |

## Advanced Topics

### Multi-Task Learning

Train single policy on multiple legal domains:

```python
# Modify environment to sample from multiple task distributions
# Use task conditioning in policy network
```

### Transfer Learning

Use pre-trained models as initialization:

```python
model = PPO.load('pretrained_general_legal.zip')
model.set_env(new_specialized_env)
model.learn(total_timesteps=50000)
```

### Ensemble Methods

Combine multiple trained policies:

```python
models = [PPO.load(f'model_{i}.zip') for i in range(5)]

# Average predictions or use voting
actions = [m.predict(obs)[0] for m in models]
final_action = most_common(actions)
```

## Next Steps

1. Train your first model with test configuration
2. Monitor training in TensorBoard
3. Evaluate trained policy on validation scenarios
4. Adjust hyperparameters based on results
5. Scale up to full training runs
6. Prepare for deployment with safety reviews

For more information, see:
- [README.md](README.md): Overview and quick start
- [SAFETY.md](SAFETY.md): Safety constraints and compliance
- [examples/](examples/): Example scripts and notebooks
