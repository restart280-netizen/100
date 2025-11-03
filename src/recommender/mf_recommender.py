import numpy as np
from typing import List, Dict, Tuple, Optional
from scipy.sparse import csr_matrix, lil_matrix
from implicit.als import AlternatingLeastSquares
from implicit.bpr import BayesianPersonalizedRanking

from .models import FeedbackInteraction


class MatrixFactorizationRecommender:
    def __init__(self, factors: int = 50, regularization: float = 0.01, 
                 iterations: int = 15, use_bpr: bool = False):
        self.factors = factors
        self.regularization = regularization
        self.iterations = iterations
        
        if use_bpr:
            self.model = BayesianPersonalizedRanking(
                factors=factors,
                regularization=regularization,
                iterations=iterations,
                learning_rate=0.01
            )
        else:
            self.model = AlternatingLeastSquares(
                factors=factors,
                regularization=regularization,
                iterations=iterations
            )
        
        self.user_id_map: Dict[str, int] = {}
        self.item_id_map: Dict[str, int] = {}
        self.reverse_user_map: Dict[int, str] = {}
        self.reverse_item_map: Dict[int, str] = {}
        
        self.interaction_matrix: Optional[csr_matrix] = None
        self.is_trained = False
    
    def add_interactions(self, interactions: List[FeedbackInteraction]):
        new_users = set()
        new_items = set()
        
        for interaction in interactions:
            if interaction.user_id not in self.user_id_map:
                user_idx = len(self.user_id_map)
                self.user_id_map[interaction.user_id] = user_idx
                self.reverse_user_map[user_idx] = interaction.user_id
                new_users.add(interaction.user_id)
            
            if interaction.template_id not in self.item_id_map:
                item_idx = len(self.item_id_map)
                self.item_id_map[interaction.template_id] = item_idx
                self.reverse_item_map[item_idx] = interaction.template_id
                new_items.add(interaction.template_id)
        
        num_users = len(self.user_id_map)
        num_items = len(self.item_id_map)
        
        if self.interaction_matrix is None:
            matrix = lil_matrix((num_users, num_items), dtype=np.float32)
        else:
            old_matrix = self.interaction_matrix.tolil()
            matrix = lil_matrix((num_users, num_items), dtype=np.float32)
            matrix[:old_matrix.shape[0], :old_matrix.shape[1]] = old_matrix
        
        for interaction in interactions:
            user_idx = self.user_id_map[interaction.user_id]
            item_idx = self.item_id_map[interaction.template_id]
            matrix[user_idx, item_idx] = interaction.score
        
        self.interaction_matrix = matrix.tocsr()
        
        return len(new_users), len(new_items)
    
    def train(self, show_progress: bool = False):
        if self.interaction_matrix is None or self.interaction_matrix.nnz == 0:
            raise ValueError("No interactions available for training")
        
        self.model.fit(self.interaction_matrix, show_progress=show_progress)
        self.is_trained = True
    
    def incremental_update(self, interactions: List[FeedbackInteraction], 
                          partial_iterations: int = 3, show_progress: bool = False):
        new_users, new_items = self.add_interactions(interactions)
        
        if not self.is_trained:
            self.train(show_progress=show_progress)
            return
        
        old_user_factors = self.model.user_factors
        old_item_factors = self.model.item_factors
        
        num_users = len(self.user_id_map)
        num_items = len(self.item_id_map)
        
        if old_user_factors.shape[0] < num_users:
            new_user_factors = np.random.normal(0, 0.01, 
                                               (num_users - old_user_factors.shape[0], 
                                                self.factors)).astype(np.float32)
            self.model.user_factors = np.vstack([old_user_factors, new_user_factors])
        
        if old_item_factors.shape[0] < num_items:
            new_item_factors = np.random.normal(0, 0.01,
                                               (num_items - old_item_factors.shape[0],
                                                self.factors)).astype(np.float32)
            self.model.item_factors = np.vstack([old_item_factors, new_item_factors])
        
        original_iterations = self.model.iterations
        self.model.iterations = partial_iterations
        
        try:
            self.model.fit(self.interaction_matrix, show_progress=show_progress)
        finally:
            self.model.iterations = original_iterations
    
    def get_recommendations(self, user_id: str, top_k: int = 10,
                          exclude_ids: List[str] = None) -> List[Tuple[str, float]]:
        if not self.is_trained or user_id not in self.user_id_map:
            return []
        
        user_idx = self.user_id_map[user_id]
        
        exclude_indices = []
        if exclude_ids:
            exclude_indices = [self.item_id_map[tid] for tid in exclude_ids 
                             if tid in self.item_id_map]
        
        item_ids, scores = self.model.recommend(
            user_idx,
            self.interaction_matrix[user_idx],
            N=top_k + len(exclude_indices),
            filter_already_liked_items=True
        )
        
        results = []
        for item_idx, score in zip(item_ids, scores):
            if item_idx in exclude_indices:
                continue
            template_id = self.reverse_item_map[item_idx]
            results.append((template_id, float(score)))
            if len(results) >= top_k:
                break
        
        return results
    
    def get_user_factors(self) -> Optional[np.ndarray]:
        if self.is_trained:
            return self.model.user_factors
        return None
    
    def get_item_factors(self) -> Optional[np.ndarray]:
        if self.is_trained:
            return self.model.item_factors
        return None
    
    def get_user_embedding(self, user_id: str) -> Optional[np.ndarray]:
        if not self.is_trained or user_id not in self.user_id_map:
            return None
        user_idx = self.user_id_map[user_id]
        return self.model.user_factors[user_idx]
