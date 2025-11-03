from typing import List, Dict, Optional
from pydantic import BaseModel, Field


class TemplateSchema(BaseModel):
    template_id: str
    embedding: List[float]
    metadata: Dict = Field(default_factory=dict)


class FeedbackInteractionSchema(BaseModel):
    user_id: str
    template_id: str
    score: float
    timestamp: Optional[float] = None


class RecommendationExplanation(BaseModel):
    mf_score: float
    embedding_score: float
    combined_score: float
    mf_weight: float
    embedding_weight: float


class RecommendationResponse(BaseModel):
    template_id: str
    score: float
    explanation: RecommendationExplanation
    metadata: Dict = Field(default_factory=dict)


class RecommendationsRequest(BaseModel):
    user_id: str
    top_k: int = Field(default=10, ge=1, le=100)
    exclude_ids: Optional[List[str]] = None


class AddInteractionsRequest(BaseModel):
    interactions: List[FeedbackInteractionSchema]
    incremental: bool = Field(default=False)


class ModelVersionInfo(BaseModel):
    version: str
    timestamp: Optional[str] = None
    interaction_count: Optional[int] = None
    num_users: Optional[int] = None
    num_items: Optional[int] = None
