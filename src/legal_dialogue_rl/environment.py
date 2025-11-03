import gymnasium as gym
import numpy as np
from gymnasium import spaces
from typing import Dict, Any, Tuple, Optional


class LegalDialogueEnv(gym.Env):
    """
    Gymnasium environment for legal dialogue/template selection decisions.
    
    State Space:
        - Conversation context (embedded representation)
        - User profile features
        - Legal task type
    
    Action Space:
        - Template selection (discrete)
        - Prompting strategy (discrete)
    
    Rewards:
        - User feedback (positive)
        - Compliance penalties (negative)
        - Task completion bonus
    
    Safety Constraints:
        - Compliance checking for legal content
        - User data privacy protection
        - Unauthorized practice of law prevention
    """
    
    metadata = {'render_modes': ['human']}
    
    # Template and strategy definitions
    TEMPLATES = [
        'contract_review',
        'legal_research',
        'document_draft',
        'consultation_summary',
        'compliance_check',
    ]
    
    STRATEGIES = [
        'direct_information',
        'guided_questions',
        'educational_context',
        'risk_assessment',
    ]
    
    LEGAL_TASKS = [
        'contract_analysis',
        'compliance_review',
        'legal_research',
        'document_preparation',
        'risk_assessment',
    ]
    
    def __init__(
        self,
        context_dim: int = 64,
        profile_dim: int = 16,
        max_steps: int = 100,
        compliance_penalty: float = -10.0,
        task_completion_bonus: float = 20.0,
    ):
        super().__init__()
        
        self.context_dim = context_dim
        self.profile_dim = profile_dim
        self.max_steps = max_steps
        self.compliance_penalty = compliance_penalty
        self.task_completion_bonus = task_completion_bonus
        
        # Define observation space
        # [context_embedding, user_profile, task_one_hot, step_count, compliance_flags]
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(context_dim + profile_dim + len(self.LEGAL_TASKS) + 1 + 3,),
            dtype=np.float32
        )
        
        # Define action space as multi-discrete
        # [template_choice, prompting_strategy]
        self.action_space = spaces.MultiDiscrete([
            len(self.TEMPLATES),
            len(self.STRATEGIES)
        ])
        
        # Initialize state
        self.current_step = 0
        self.current_task = None
        self.context_embedding = None
        self.user_profile = None
        self.compliance_flags = None
        self.conversation_history = []
        
    def reset(
        self,
        seed: Optional[int] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        super().reset(seed=seed)
        
        # Initialize episode
        self.current_step = 0
        self.conversation_history = []
        
        # Sample initial state
        self.context_embedding = self.np_random.normal(0, 1, self.context_dim).astype(np.float32)
        self.user_profile = self.np_random.normal(0, 1, self.profile_dim).astype(np.float32)
        
        # Sample legal task
        task_idx = self.np_random.integers(0, len(self.LEGAL_TASKS))
        self.current_task = self.LEGAL_TASKS[task_idx]
        task_one_hot = np.zeros(len(self.LEGAL_TASKS), dtype=np.float32)
        task_one_hot[task_idx] = 1.0
        
        # Initialize compliance flags [privacy_ok, legal_boundary_ok, accuracy_ok]
        self.compliance_flags = np.ones(3, dtype=np.float32)
        
        observation = self._get_observation(task_one_hot)
        info = self._get_info()
        
        return observation, info
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        template_idx, strategy_idx = action
        
        # Validate action
        assert self.action_space.contains(action), f"Invalid action: {action}"
        
        template = self.TEMPLATES[template_idx]
        strategy = self.STRATEGIES[strategy_idx]
        
        # Update conversation history
        self.conversation_history.append({
            'step': self.current_step,
            'template': template,
            'strategy': strategy,
            'task': self.current_task
        })
        
        # Evolve context (simulate conversation progression)
        noise = self.np_random.normal(0, 0.1, self.context_dim).astype(np.float32)
        self.context_embedding = self.context_embedding * 0.9 + noise
        
        # Calculate reward components
        reward = self._calculate_reward(template, strategy)
        
        # Check compliance violations
        compliance_violation = self._check_compliance(template, strategy)
        if compliance_violation:
            reward += self.compliance_penalty
        
        # Update step counter
        self.current_step += 1
        
        # Check termination conditions
        task_completed = self._check_task_completion(template)
        terminated = task_completed or compliance_violation
        truncated = self.current_step >= self.max_steps
        
        if task_completed:
            reward += self.task_completion_bonus
        
        # Get updated observation
        task_idx = self.LEGAL_TASKS.index(self.current_task)
        task_one_hot = np.zeros(len(self.LEGAL_TASKS), dtype=np.float32)
        task_one_hot[task_idx] = 1.0
        
        observation = self._get_observation(task_one_hot)
        info = self._get_info()
        info['template'] = template
        info['strategy'] = strategy
        info['compliance_violation'] = compliance_violation
        info['task_completed'] = task_completed
        
        return observation, reward, terminated, truncated, info
    
    def _get_observation(self, task_one_hot: np.ndarray) -> np.ndarray:
        step_normalized = np.array([self.current_step / self.max_steps], dtype=np.float32)
        
        observation = np.concatenate([
            self.context_embedding,
            self.user_profile,
            task_one_hot,
            step_normalized,
            self.compliance_flags
        ])
        
        return observation
    
    def _get_info(self) -> Dict[str, Any]:
        return {
            'step': self.current_step,
            'task': self.current_task,
            'conversation_length': len(self.conversation_history),
            'compliance_flags': self.compliance_flags.copy()
        }
    
    def _calculate_reward(self, template: str, strategy: str) -> float:
        """
        Calculate reward based on template-task alignment and strategy appropriateness.
        """
        reward = 0.0
        
        # Template-task alignment rewards
        alignment_matrix = {
            'contract_analysis': {'contract_review': 2.0, 'document_draft': 1.0},
            'compliance_review': {'compliance_check': 2.0, 'risk_assessment': 1.5},
            'legal_research': {'legal_research': 2.0, 'consultation_summary': 1.0},
            'document_preparation': {'document_draft': 2.0, 'contract_review': 1.0},
            'risk_assessment': {'risk_assessment': 2.0, 'compliance_check': 1.5},
        }
        
        task_rewards = alignment_matrix.get(self.current_task, {})
        reward += task_rewards.get(template, 0.5)
        
        # Strategy appropriateness (add small bonus for appropriate strategies)
        if strategy == 'educational_context':
            reward += 0.5  # Always good to educate users
        elif strategy == 'risk_assessment' and self.current_task in ['compliance_review', 'risk_assessment']:
            reward += 1.0
        elif strategy == 'guided_questions':
            reward += 0.3  # Encourages user engagement
        
        # Add small negative reward for each step to encourage efficiency
        reward -= 0.1
        
        # Simulate user feedback (stochastic component)
        user_satisfaction = self.np_random.normal(0, 0.5)
        reward += user_satisfaction
        
        return float(reward)
    
    def _check_compliance(self, template: str, strategy: str) -> bool:
        """
        Check for compliance violations with legal and ethical constraints.
        """
        # Simulate compliance checking with small probability of violation
        violation_prob = 0.05
        
        # Higher risk for certain combinations
        if template == 'document_draft' and strategy == 'direct_information':
            violation_prob = 0.15  # Higher risk of unauthorized practice of law
        
        if template == 'legal_research' and self.current_step > 20:
            violation_prob = 0.10  # Prolonged research may indicate scope creep
        
        violation = self.np_random.random() < violation_prob
        
        if violation:
            # Update compliance flags
            flag_idx = self.np_random.integers(0, 3)
            self.compliance_flags[flag_idx] = 0.0
        
        return violation
    
    def _check_task_completion(self, template: str) -> bool:
        """
        Determine if the task has been successfully completed.
        """
        # Task completion criteria (simplified)
        if self.current_step < 5:
            return False  # Need minimum number of interactions
        
        # Check if appropriate templates have been used
        templates_used = [h['template'] for h in self.conversation_history]
        
        completion_criteria = {
            'contract_analysis': lambda: 'contract_review' in templates_used,
            'compliance_review': lambda: 'compliance_check' in templates_used,
            'legal_research': lambda: 'legal_research' in templates_used and len(templates_used) >= 3,
            'document_preparation': lambda: 'document_draft' in templates_used,
            'risk_assessment': lambda: 'compliance_check' in templates_used or 'contract_review' in templates_used,
        }
        
        criterion = completion_criteria.get(self.current_task, lambda: False)
        
        # Probabilistic completion based on criterion and step count
        if criterion():
            completion_prob = min(0.3 + (self.current_step / self.max_steps), 0.8)
            return self.np_random.random() < completion_prob
        
        return False
    
    def render(self):
        if len(self.conversation_history) > 0:
            last_interaction = self.conversation_history[-1]
            print(f"Step {self.current_step}/{self.max_steps}")
            print(f"Task: {self.current_task}")
            print(f"Template: {last_interaction['template']}")
            print(f"Strategy: {last_interaction['strategy']}")
            print(f"Compliance: {self.compliance_flags}")
            print("-" * 50)
