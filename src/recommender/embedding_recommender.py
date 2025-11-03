import numpy as np
from typing import List, Dict, Tuple
from sklearn.metrics.pairwise import cosine_similarity

from .models import Template, RecommendationResult


class EmbeddingRecommender:
    def __init__(self):
        self.templates: Dict[str, Template] = {}
        self.embedding_matrix = None
        self.template_ids = []
    
    def add_template(self, template: Template):
        self.templates[template.template_id] = template
        self._rebuild_matrix()
    
    def add_templates(self, templates: List[Template]):
        for template in templates:
            self.templates[template.template_id] = template
        self._rebuild_matrix()
    
    def _rebuild_matrix(self):
        if not self.templates:
            self.embedding_matrix = None
            self.template_ids = []
            return
        
        self.template_ids = sorted(self.templates.keys())
        embeddings = [self.templates[tid].embedding for tid in self.template_ids]
        self.embedding_matrix = np.array(embeddings)
    
    def get_similar_templates(self, template_id: str, top_k: int = 10, 
                            exclude_ids: List[str] = None) -> List[Tuple[str, float]]:
        if template_id not in self.templates or self.embedding_matrix is None:
            return []
        
        query_embedding = self.templates[template_id].embedding.reshape(1, -1)
        similarities = cosine_similarity(query_embedding, self.embedding_matrix)[0]
        
        results = []
        for idx, score in enumerate(similarities):
            tid = self.template_ids[idx]
            if tid == template_id:
                continue
            if exclude_ids and tid in exclude_ids:
                continue
            results.append((tid, float(score)))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]
    
    def get_recommendations_by_user_profile(self, user_embedding: np.ndarray, 
                                           top_k: int = 10,
                                           exclude_ids: List[str] = None) -> List[Tuple[str, float]]:
        if self.embedding_matrix is None:
            return []
        
        query_embedding = user_embedding.reshape(1, -1)
        similarities = cosine_similarity(query_embedding, self.embedding_matrix)[0]
        
        results = []
        for idx, score in enumerate(similarities):
            tid = self.template_ids[idx]
            if exclude_ids and tid in exclude_ids:
                continue
            results.append((tid, float(score)))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]
    
    def get_embeddings(self) -> Dict[str, np.ndarray]:
        return {tid: template.embedding for tid, template in self.templates.items()}
