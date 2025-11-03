import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timezone

from .models import (
    FeedbackInteraction, Template, RecommendationResult, ModelState
)
from .embedding_recommender import EmbeddingRecommender
from .mf_recommender import MatrixFactorizationRecommender
from .storage import S3ModelStorage


class HybridRecommender:
    def __init__(
        self,
        embedding_weight: float = 0.5,
        mf_weight: float = 0.5,
        mf_factors: int = 50,
        mf_regularization: float = 0.01,
        mf_iterations: int = 15,
        storage: Optional[S3ModelStorage] = None
    ):
        self.embedding_weight = embedding_weight
        self.mf_weight = mf_weight
        
        self.embedding_recommender = EmbeddingRecommender()
        self.mf_recommender = MatrixFactorizationRecommender(
            factors=mf_factors,
            regularization=mf_regularization,
            iterations=mf_iterations
        )
        
        self.storage = storage
        self.interaction_count = 0
        self.version = self._generate_version()
    
    def _generate_version(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    
    def _get_user_profile_embedding(self, user_id: str) -> Optional[np.ndarray]:
        if user_id not in self.mf_recommender.user_id_map:
            return None
        
        user_idx = self.mf_recommender.user_id_map[user_id]
        
        if self.mf_recommender.interaction_matrix is None:
            return None
        
        user_interactions = self.mf_recommender.interaction_matrix[user_idx].toarray()[0]
        
        profile_embedding = None
        total_weight = 0.0
        
        for item_idx, score in enumerate(user_interactions):
            if score > 0:
                template_id = self.mf_recommender.reverse_item_map[item_idx]
                if template_id in self.embedding_recommender.templates:
                    template_emb = self.embedding_recommender.templates[template_id].embedding
                    if profile_embedding is None:
                        profile_embedding = score * template_emb
                    else:
                        profile_embedding += score * template_emb
                    total_weight += score
        
        if profile_embedding is not None and total_weight > 0:
            profile_embedding /= total_weight
            return profile_embedding
        
        return None
    
    def add_templates(self, templates: List[Template]):
        self.embedding_recommender.add_templates(templates)
    
    def add_interactions(self, interactions: List[FeedbackInteraction], 
                        train: bool = True, show_progress: bool = False):
        self.mf_recommender.add_interactions(interactions)
        self.interaction_count += len(interactions)
        
        if train:
            self.mf_recommender.train(show_progress=show_progress)
    
    def incremental_update(self, interactions: List[FeedbackInteraction],
                          partial_iterations: int = 3, show_progress: bool = False):
        self.mf_recommender.incremental_update(
            interactions, 
            partial_iterations=partial_iterations,
            show_progress=show_progress
        )
        self.interaction_count += len(interactions)
    
    def get_recommendations(
        self,
        user_id: str,
        top_k: int = 10,
        exclude_ids: Optional[List[str]] = None
    ) -> List[RecommendationResult]:
        exclude_ids = exclude_ids or []
        
        mf_recs = self.mf_recommender.get_recommendations(
            user_id, top_k=top_k * 2, exclude_ids=exclude_ids
        )
        
        user_embedding = self._get_user_profile_embedding(user_id)
        
        if user_embedding is not None:
            emb_recs = self.embedding_recommender.get_recommendations_by_user_profile(
                user_embedding, top_k=top_k * 2, exclude_ids=exclude_ids
            )
        else:
            emb_recs = []
        
        mf_scores = {tid: score for tid, score in mf_recs}
        emb_scores = {tid: score for tid, score in emb_recs}
        
        all_template_ids = set(mf_scores.keys()) | set(emb_scores.keys())
        
        combined_results = []
        for template_id in all_template_ids:
            mf_score = mf_scores.get(template_id, 0.0)
            emb_score = emb_scores.get(template_id, 0.0)
            
            if mf_score > 0:
                mf_score_norm = mf_score
            else:
                mf_score_norm = 0.0
            
            if emb_score > 0:
                emb_score_norm = emb_score
            else:
                emb_score_norm = 0.0
            
            combined_score = (
                self.mf_weight * mf_score_norm + 
                self.embedding_weight * emb_score_norm
            )
            
            explanation = {
                'mf_score': float(mf_score_norm),
                'embedding_score': float(emb_score_norm),
                'combined_score': float(combined_score),
                'mf_weight': self.mf_weight,
                'embedding_weight': self.embedding_weight
            }
            
            template = self.embedding_recommender.templates.get(template_id)
            metadata = template.metadata if template else {}
            
            combined_results.append(
                RecommendationResult(
                    template_id=template_id,
                    score=combined_score,
                    explanation=explanation,
                    metadata=metadata
                )
            )
        
        combined_results.sort(key=lambda x: x.score, reverse=True)
        return combined_results[:top_k]
    
    def save_model(self, version: Optional[str] = None) -> str:
        if self.storage is None:
            raise ValueError("Storage not configured")
        
        if version is None:
            version = self._generate_version()
        
        model_state = ModelState(
            version=version,
            user_factors=self.mf_recommender.get_user_factors(),
            item_factors=self.mf_recommender.get_item_factors(),
            user_id_map=self.mf_recommender.user_id_map,
            item_id_map=self.mf_recommender.item_id_map,
            embeddings=self.embedding_recommender.get_embeddings(),
            interaction_count=self.interaction_count
        )
        
        saved_version = self.storage.save_model(model_state)
        self.version = saved_version
        return saved_version
    
    def load_model(self, version: Optional[str] = None):
        if self.storage is None:
            raise ValueError("Storage not configured")
        
        model_state = self.storage.load_model(version)
        if model_state is None:
            raise ValueError(f"Model version {version} not found")
        
        self.mf_recommender.user_id_map = model_state.user_id_map
        self.mf_recommender.item_id_map = model_state.item_id_map
        self.mf_recommender.reverse_user_map = {
            v: k for k, v in model_state.user_id_map.items()
        }
        self.mf_recommender.reverse_item_map = {
            v: k for k, v in model_state.item_id_map.items()
        }
        
        if model_state.user_factors is not None:
            self.mf_recommender.model.user_factors = model_state.user_factors
            self.mf_recommender.model.item_factors = model_state.item_factors
            self.mf_recommender.is_trained = True
        
        templates = [
            Template(template_id=tid, embedding=emb)
            for tid, emb in model_state.embeddings.items()
        ]
        self.embedding_recommender.add_templates(templates)
        
        self.interaction_count = model_state.interaction_count
        self.version = model_state.version
    
    def list_model_versions(self) -> List[Dict]:
        if self.storage is None:
            raise ValueError("Storage not configured")
        return self.storage.list_versions()
