import pytest
import numpy as np
from src.recommender import (
    HybridRecommender,
    FeedbackInteraction,
    Template
)


@pytest.fixture
def sample_templates():
    np.random.seed(42)
    templates = []
    for i in range(10):
        templates.append(
            Template(
                template_id=f"template_{i}",
                embedding=np.random.randn(50).astype(np.float32),
                metadata={"name": f"Template {i}"}
            )
        )
    return templates


@pytest.fixture
def sample_interactions():
    interactions = []
    for user_idx in range(5):
        for item_idx in range(7):
            if np.random.rand() > 0.3:
                interactions.append(
                    FeedbackInteraction(
                        user_id=f"user_{user_idx}",
                        template_id=f"template_{item_idx}",
                        score=float(np.random.randint(1, 6))
                    )
                )
    return interactions


@pytest.fixture
def recommender(sample_templates):
    rec = HybridRecommender(
        embedding_weight=0.5,
        mf_weight=0.5,
        mf_factors=20,
        mf_iterations=10
    )
    rec.add_templates(sample_templates)
    return rec


def test_add_templates(recommender):
    assert len(recommender.embedding_recommender.templates) == 10


def test_add_interactions(recommender, sample_interactions):
    recommender.add_interactions(sample_interactions, train=True)
    assert recommender.mf_recommender.is_trained
    assert recommender.interaction_count == len(sample_interactions)


def test_get_recommendations(recommender, sample_interactions):
    recommender.add_interactions(sample_interactions, train=True)
    
    recs = recommender.get_recommendations("user_0", top_k=5)
    
    assert len(recs) <= 5
    assert all(r.score >= 0 for r in recs)
    assert all('mf_score' in r.explanation for r in recs)
    assert all('embedding_score' in r.explanation for r in recs)
    assert all('combined_score' in r.explanation for r in recs)


def test_incremental_update(recommender, sample_interactions):
    initial_interactions = sample_interactions[:20]
    new_interactions = sample_interactions[20:]
    
    recommender.add_interactions(initial_interactions, train=True)
    initial_count = recommender.interaction_count
    
    recommender.incremental_update(new_interactions, partial_iterations=2)
    
    assert recommender.interaction_count == initial_count + len(new_interactions)
    assert recommender.mf_recommender.is_trained


def test_recommendations_with_new_user(recommender, sample_interactions):
    recommender.add_interactions(sample_interactions, train=True)
    
    new_interactions = [
        FeedbackInteraction(
            user_id="new_user",
            template_id="template_1",
            score=5.0
        ),
        FeedbackInteraction(
            user_id="new_user",
            template_id="template_3",
            score=4.0
        )
    ]
    
    recommender.incremental_update(new_interactions)
    
    recs = recommender.get_recommendations("new_user", top_k=5)
    assert len(recs) > 0


def test_combined_scores(recommender, sample_interactions):
    recommender.add_interactions(sample_interactions, train=True)
    
    recs = recommender.get_recommendations("user_0", top_k=5)
    
    for rec in recs:
        mf_score = rec.explanation['mf_score']
        emb_score = rec.explanation['embedding_score']
        combined = rec.explanation['combined_score']
        mf_weight = rec.explanation['mf_weight']
        emb_weight = rec.explanation['embedding_weight']
        
        expected = mf_weight * mf_score + emb_weight * emb_score
        assert abs(combined - expected) < 0.001
