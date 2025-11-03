"""
Example usage of the hybrid recommender system.
This script demonstrates the key features with a simple dataset.
"""

import numpy as np
from src.recommender import (
    HybridRecommender,
    FeedbackInteraction,
    Template
)


def main():
    print("=" * 60)
    print("Hybrid Recommender System - Example Usage")
    print("=" * 60)
    
    np.random.seed(42)
    
    print("\n1. Creating templates with embeddings...")
    templates = []
    for i in range(15):
        templates.append(
            Template(
                template_id=f"clause_{i}",
                embedding=np.random.randn(50).astype(np.float32),
                metadata={
                    "title": f"Clause Template {i}",
                    "category": ["privacy", "payment", "liability", "termination"][i % 4]
                }
            )
        )
    print(f"   Created {len(templates)} clause templates")
    
    print("\n2. Initializing hybrid recommender...")
    recommender = HybridRecommender(
        embedding_weight=0.5,
        mf_weight=0.5,
        mf_factors=30
    )
    recommender.add_templates(templates)
    print("   ✓ Recommender initialized with templates")
    
    print("\n3. Adding user interactions...")
    interactions = []
    
    for user_id in ["lawyer_alice", "lawyer_bob", "lawyer_charlie"]:
        clause_preferences = np.random.choice(15, size=7, replace=False)
        for clause_idx in clause_preferences:
            score = np.random.uniform(3.0, 5.0)
            interactions.append(
                FeedbackInteraction(
                    user_id=user_id,
                    template_id=f"clause_{clause_idx}",
                    score=score
                )
            )
    
    print(f"   Created {len(interactions)} interactions from 3 users")
    
    print("\n4. Training the model...")
    recommender.add_interactions(interactions, train=True)
    print("   ✓ Model trained successfully")
    
    print("\n5. Getting recommendations for 'lawyer_alice'...")
    recs = recommender.get_recommendations("lawyer_alice", top_k=5)
    
    print(f"\n   Top 5 Recommendations:")
    print("   " + "-" * 58)
    for i, rec in enumerate(recs, 1):
        print(f"\n   {i}. {rec.template_id}")
        print(f"      Title: {rec.metadata.get('title', 'N/A')}")
        print(f"      Category: {rec.metadata.get('category', 'N/A')}")
        print(f"      Combined Score: {rec.score:.4f}")
        print(f"      ├─ MF Score: {rec.explanation['mf_score']:.4f}")
        print(f"      └─ Embedding Score: {rec.explanation['embedding_score']:.4f}")
    
    print("\n6. Demonstrating incremental update...")
    new_interactions = [
        FeedbackInteraction(
            user_id="lawyer_alice",
            template_id="clause_10",
            score=5.0
        ),
        FeedbackInteraction(
            user_id="lawyer_david",
            template_id="clause_5",
            score=4.5
        )
    ]
    
    print(f"   Adding {len(new_interactions)} new interactions...")
    recommender.incremental_update(new_interactions, partial_iterations=3)
    print("   ✓ Incremental update completed (no full retrain)")
    
    print("\n7. Getting updated recommendations...")
    updated_recs = recommender.get_recommendations("lawyer_alice", top_k=3)
    
    print(f"\n   Updated Top 3 Recommendations:")
    print("   " + "-" * 58)
    for i, rec in enumerate(updated_recs, 1):
        print(f"   {i}. {rec.template_id} - Score: {rec.score:.4f}")
    
    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)
    print("\nKey Features Demonstrated:")
    print("  ✓ Hybrid scoring (embeddings + matrix factorization)")
    print("  ✓ Explainable recommendations with score breakdown")
    print("  ✓ Incremental updates without full retraining")
    print("  ✓ Metadata support for templates")
    print()


if __name__ == "__main__":
    main()
