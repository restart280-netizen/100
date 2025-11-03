# Legal Dialogue RL Environment

A Reinforcement Learning environment for legal dialogue and template selection decisions, built with Gymnasium and Stable-Baselines3.

## Overview

This project provides a complete RL training pipeline for legal AI assistants that need to make decisions about template selection, prompting strategies, and dialogue management while respecting legal compliance constraints.

### Key Features

- **Gymnasium Environment**: Custom `LegalDialogueEnv` that models dialogue/template selection decisions
- **State Space**: Conversation context embeddings, user profiles, and legal task types
- **Action Space**: Template choices (5 options) and prompting strategies (4 options)
- **Reward Structure**: User feedback rewards, compliance penalties, and task completion bonuses
- **Safety Constraints**: Built-in compliance checking for legal and ethical boundaries
- **Training Algorithms**: PPO and SAC implementations with Stable-Baselines3
- **Curriculum Learning**: Progressive difficulty scaling for better learning
- **Offline Dataset Support**: Adapter for logged interactions and behavior cloning
- **S3 Storage**: Mock S3 storage for policy artifacts (production-ready)
- **Comprehensive Testing**: Unit tests for all components

## Installation

### Requirements

- Python 3.8+
- PyTorch 2.0+
- Gymnasium 0.29+
- Stable-Baselines3 2.1+

### Setup

```bash
# Clone the repository
git clone <repository-url>
cd legal-dialogue-rl

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install package in development mode
pip install -e .
```

## Quick Start

### Using the Environment

```python
import gymnasium as gym
from legal_dialogue_rl import LegalDialogueEnv

# Create environment
env = gym.make('LegalDialogue-v0')

# Reset environment
obs, info = env.reset()

# Take a step
action = env.action_space.sample()
obs, reward, terminated, truncated, info = env.step(action)

print(f"Task: {info['task']}")
print(f"Template: {info['template']}")
print(f"Strategy: {info['strategy']}")
print(f"Compliance: {info['compliance_violation']}")
```

### Training Agents

#### Basic Training

```bash
# Train both PPO and SAC agents
python -m legal_dialogue_rl.train --algorithm both --output-dir models

# Train only PPO
python -m legal_dialogue_rl.train --algorithm ppo --output-dir models

# Train with curriculum learning
python -m legal_dialogue_rl.train --algorithm ppo --curriculum
```

#### Custom Configuration

```bash
# Use custom config file
python -m legal_dialogue_rl.train --config config/train_config.yaml
```

#### Configuration Options

Edit `config/train_config.yaml`:

```yaml
# Environment parameters
context_dim: 64
profile_dim: 16
max_steps: 100
compliance_penalty: -10.0
task_completion_bonus: 20.0

# Training parameters
total_timesteps: 100000
checkpoint_freq: 10000
eval_freq: 5000

# Algorithm-specific parameters
ppo_learning_rate: 0.0003
sac_learning_rate: 0.0003
```

## Environment Details

### State Space

The observation is a concatenated vector containing:
- **Context Embedding** (64 dims): Conversation context representation
- **User Profile** (16 dims): User characteristics and preferences
- **Task One-Hot** (5 dims): Current legal task type
- **Step Counter** (1 dim): Normalized episode progress
- **Compliance Flags** (3 dims): Privacy, legal boundary, and accuracy flags

Total observation dimension: 89

### Action Space

Multi-discrete action space with two components:
1. **Template Selection** (5 choices):
   - `contract_review`
   - `legal_research`
   - `document_draft`
   - `consultation_summary`
   - `compliance_check`

2. **Prompting Strategy** (4 choices):
   - `direct_information`
   - `guided_questions`
   - `educational_context`
   - `risk_assessment`

### Reward Structure

Rewards are calculated based on:
- **Template-Task Alignment** (+0.5 to +2.0): Higher rewards for appropriate template choices
- **Strategy Appropriateness** (+0.3 to +1.0): Bonus for suitable prompting strategies
- **User Satisfaction** (stochastic): Simulated user feedback
- **Efficiency Penalty** (-0.1 per step): Encourages concise interactions
- **Task Completion Bonus** (+20.0): Awarded upon successful task completion
- **Compliance Penalty** (-10.0): Applied for ethical/legal violations

### Legal Tasks

The environment supports five legal task types:
1. `contract_analysis`: Contract review and analysis
2. `compliance_review`: Regulatory compliance checking
3. `legal_research`: Legal precedent and statute research
4. `document_preparation`: Legal document drafting
5. `risk_assessment`: Legal risk evaluation

### Safety Constraints

The environment enforces three types of compliance:
1. **Privacy Protection**: User data confidentiality
2. **Legal Boundaries**: Prevention of unauthorized practice of law
3. **Accuracy Requirements**: Ensuring correct legal information

Violations trigger penalties and potentially terminate episodes.

## Training Features

### Curriculum Learning

Progressive difficulty scaling across three stages:

1. **Simple Tasks** (0-10K steps):
   - Limited task types (contract analysis, compliance review)
   - Shorter episodes (max 20 steps)
   - Lower compliance penalties

2. **Medium Tasks** (10K-20K steps):
   - Additional task types (legal research)
   - Medium episodes (max 50 steps)
   - Standard compliance penalties

3. **Complex Tasks** (20K+ steps):
   - All task types
   - Full episodes (max 100 steps)
   - Full compliance penalties

### Offline Dataset

The `OfflineDatasetAdapter` supports:
- Loading logged human interactions
- Generating synthetic trajectories for bootstrapping
- Behavior cloning pre-training
- Offline RL training

```python
from legal_dialogue_rl.offline_dataset import OfflineDatasetAdapter

dataset = OfflineDatasetAdapter(observation_dim=89, action_dim=2)
dataset.generate_synthetic_data(num_trajectories=100, trajectory_length=50)

batch = dataset.sample_batch(batch_size=32)
```

### S3 Storage

Policy artifacts are automatically saved to S3 (or mocked S3 for testing):

```python
from legal_dialogue_rl.storage import S3PolicyStorage

# Using mock S3 (default for testing)
with S3PolicyStorage(use_mock=True) as storage:
    storage.save_policy('models/ppo_model.zip', 'ppo_final')
    
    # List available policies
    policies = storage.list_policies()
    
    # Load a policy
    path = storage.load_policy('ppo_final')
```

## Testing

Run the complete test suite:

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=legal_dialogue_rl --cov-report=html

# Run specific test file
pytest tests/test_environment.py -v

# Run specific test
pytest tests/test_environment.py::TestLegalDialogueEnv::test_reset -v
```

### Test Coverage

The test suite includes:
- Environment step logic validation
- Compliance checking
- Reward calculation
- State transitions
- Offline dataset operations
- S3 storage operations (mocked)
- Action space wrappers
- Safety constraints

## Project Structure

```
legal-dialogue-rl/
├── src/
│   └── legal_dialogue_rl/
│       ├── __init__.py              # Package init & Gymnasium registration
│       ├── environment.py           # Core environment implementation
│       ├── train.py                 # Training script
│       ├── offline_dataset.py       # Offline data adapter & curriculum
│       ├── storage.py               # S3 storage interface
│       └── wrappers.py              # Environment wrappers
├── tests/
│   ├── test_environment.py          # Environment tests
│   ├── test_offline_dataset.py      # Dataset tests
│   ├── test_storage.py              # Storage tests
│   └── test_wrappers.py             # Wrapper tests
├── config/
│   └── train_config.yaml            # Training configuration
├── requirements.txt                 # Dependencies
├── setup.py                         # Package setup
└── README.md                        # This file
```

## Safety & Ethical Considerations

### Design Principles

1. **No Unauthorized Practice of Law**: The system should provide information and guidance, not legal advice
2. **Privacy First**: User data must be protected and handled according to regulations
3. **Transparency**: Decisions should be explainable and auditable
4. **Human Oversight**: Critical decisions require human lawyer review
5. **Continuous Monitoring**: Compliance metrics tracked throughout training and deployment

### Usage Guidelines

⚠️ **Important Safety Notes**:

- This environment is designed for research and development of AI assistants
- Trained policies should NOT be deployed without thorough legal review
- Human lawyers must supervise and validate all legal outputs
- Compliance with bar association rules and regulations is essential
- Users should be clearly informed they are interacting with an AI system
- Critical legal decisions must involve licensed attorneys

### Compliance Monitoring

The environment tracks three compliance flags:
- `privacy_ok`: Data privacy protection status
- `legal_boundary_ok`: Unauthorized practice prevention
- `accuracy_ok`: Information correctness verification

Monitor these flags during training and deployment:

```python
obs, info = env.reset()
compliance = info['compliance_flags']
print(f"Privacy: {compliance[0]}, Boundaries: {compliance[1]}, Accuracy: {compliance[2]}")
```

## Advanced Usage

### Custom Environment Variants

```python
from legal_dialogue_rl import LegalDialogueEnv

# Create stricter compliance environment
env = LegalDialogueEnv(
    compliance_penalty=-50.0,  # Stricter penalties
    task_completion_bonus=50.0,  # Higher rewards
    max_steps=50  # Shorter episodes
)
```

### Custom Wrappers

```python
from legal_dialogue_rl.wrappers import FlattenActionWrapper, SafetyConstraintWrapper

env = LegalDialogueEnv()
env = FlattenActionWrapper(env)  # Flatten action space
env = SafetyConstraintWrapper(env, max_compliance_violations=2)  # Add safety
```

### Loading Trained Models

```python
from stable_baselines3 import PPO
from legal_dialogue_rl.storage import S3PolicyStorage

# Load from S3
with S3PolicyStorage(use_mock=False) as storage:
    model_path = storage.load_policy('ppo_final_model')
    model = PPO.load(model_path)

# Use for inference
env = gym.make('LegalDialogue-v0')
obs, info = env.reset()
action, _states = model.predict(obs, deterministic=True)
obs, reward, terminated, truncated, info = env.step(action)
```

## Troubleshooting

### Common Issues

**Issue**: Environment not registered
```python
# Solution: Import the package first
import legal_dialogue_rl
env = gym.make('LegalDialogue-v0')
```

**Issue**: Action space mismatch with algorithms
```python
# Solution: Use FlattenActionWrapper
from legal_dialogue_rl.wrappers import FlattenActionWrapper
env = FlattenActionWrapper(env)
```

**Issue**: S3 connection errors
```python
# Solution: Use mock S3 for testing
storage = S3PolicyStorage(use_mock=True)
```

## Contributing

Contributions are welcome! Areas for improvement:
- Additional legal task types
- More sophisticated compliance checking
- Real-world logged interaction datasets
- Advanced curriculum strategies
- Multi-agent environments
- Improved reward shaping

## License

[Specify your license here]

## Citation

If you use this environment in your research, please cite:

```bibtex
@software{legal_dialogue_rl,
  title={Legal Dialogue RL Environment},
  author={[Your Name]},
  year={2024},
  url={[Repository URL]}
}
```

## Contact

For questions, issues, or collaboration opportunities:
- GitHub Issues: [Repository URL]/issues
- Email: [Your Email]

---

**Disclaimer**: This software is for research and development purposes only. It does not constitute legal advice and should not be used as a substitute for consultation with a licensed attorney.
