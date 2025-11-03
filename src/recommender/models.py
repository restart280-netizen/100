from typing import Dict, List, Optional
from dataclasses import dataclass, field
import numpy as np


@dataclass
class FeedbackInteraction:
    user_id: str
    template_id: str
    score: float
    timestamp: Optional[float] = None


@dataclass
class Template:
    template_id: str
    embedding: np.ndarray
    metadata: Dict = field(default_factory=dict)


@dataclass
class RecommendationResult:
    template_id: str
    score: float
    explanation: Dict[str, float]
    metadata: Dict = field(default_factory=dict)


@dataclass
class ModelState:
    version: str
    user_factors: Optional[np.ndarray] = None
    item_factors: Optional[np.ndarray] = None
    user_id_map: Dict[str, int] = field(default_factory=dict)
    item_id_map: Dict[str, int] = field(default_factory=dict)
    embeddings: Dict[str, np.ndarray] = field(default_factory=dict)
    interaction_count: int = 0
