import gymnasium as gym
import numpy as np
from gymnasium import spaces


class FlattenActionWrapper(gym.ActionWrapper):
    """
    Wrapper to flatten MultiDiscrete action space to Discrete for compatibility
    with certain RL algorithms.
    """
    
    def __init__(self, env):
        super().__init__(env)
        
        if isinstance(env.action_space, spaces.MultiDiscrete):
            self.nvec = env.action_space.nvec
            self.total_actions = int(np.prod(self.nvec))
            self.action_space = spaces.Discrete(self.total_actions)
        else:
            raise ValueError("This wrapper only works with MultiDiscrete action spaces")
    
    def action(self, action: int) -> np.ndarray:
        """Convert flat action to multi-discrete action."""
        multi_action = []
        remaining = action
        
        for n in reversed(self.nvec):
            multi_action.insert(0, remaining % n)
            remaining //= n
        
        return np.array(multi_action, dtype=np.int64)
    
    def reverse_action(self, action: np.ndarray) -> int:
        """Convert multi-discrete action to flat action."""
        flat_action = 0
        multiplier = 1
        
        for i in reversed(range(len(self.nvec))):
            flat_action += action[i] * multiplier
            multiplier *= self.nvec[i]
        
        return int(flat_action)


class SafetyConstraintWrapper(gym.Wrapper):
    """
    Wrapper that enforces safety constraints on the environment.
    Prevents certain action combinations and monitors compliance.
    """
    
    def __init__(self, env, max_compliance_violations: int = 3):
        super().__init__(env)
        self.max_compliance_violations = max_compliance_violations
        self.compliance_violation_count = 0
    
    def reset(self, **kwargs):
        self.compliance_violation_count = 0
        return self.env.reset(**kwargs)
    
    def step(self, action):
        obs, reward, terminated, truncated, info = self.env.step(action)
        
        if info.get('compliance_violation', False):
            self.compliance_violation_count += 1
            
            if self.compliance_violation_count >= self.max_compliance_violations:
                terminated = True
                reward += -50.0  # Large penalty for repeated violations
                info['safety_terminated'] = True
        
        return obs, reward, terminated, truncated, info


class RewardShapingWrapper(gym.Wrapper):
    """
    Wrapper for additional reward shaping to guide learning.
    """
    
    def __init__(self, env, diversity_bonus: float = 0.1):
        super().__init__(env)
        self.diversity_bonus = diversity_bonus
        self.action_counts = {}
    
    def reset(self, **kwargs):
        self.action_counts = {}
        return self.env.reset(**kwargs)
    
    def step(self, action):
        obs, reward, terminated, truncated, info = self.env.step(action)
        
        action_key = tuple(action) if isinstance(action, np.ndarray) else action
        self.action_counts[action_key] = self.action_counts.get(action_key, 0) + 1
        
        total_actions = sum(self.action_counts.values())
        action_diversity = len(self.action_counts) / max(total_actions, 1)
        
        reward += self.diversity_bonus * action_diversity
        info['action_diversity'] = action_diversity
        
        return obs, reward, terminated, truncated, info
