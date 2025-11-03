from gymnasium.envs.registration import register

from legal_dialogue_rl.environment import LegalDialogueEnv

register(
    id='LegalDialogue-v0',
    entry_point='legal_dialogue_rl.environment:LegalDialogueEnv',
    max_episode_steps=100,
)

__version__ = '0.1.0'
__all__ = ['LegalDialogueEnv']
