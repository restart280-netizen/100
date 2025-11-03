#!/usr/bin/env python3
"""
Command-line interface for the hybrid recommender system.
Useful for quick testing and demonstrations.
"""

import argparse
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.recommender import (
    HybridRecommender,
    FeedbackInteraction,
    Template,
    S3ModelStorage
)


def generate_sample_data(num_templates=20, num_users=10, num_interactions=50):
    np.random.seed(42)
    
    templates = []
    for i in range(num_templates):
        templates.append(
            Template(
                template_id=f"template_{i}",
                embedding=np.random.randn(50).astype(np.float32),
                metadata={"name": f"Template {i}"}
            )
        )
    
    interactions = []
    for _ in range(num_interactions):
        user_id = f"user_{np.random.randint(0, num_users)}"
        template_id = f"template_{np.random.randint(0, num_templates)}"
        score = float(np.random.randint(1, 6))
        
        interactions.append(
            FeedbackInteraction(user_id=user_id, template_id=template_id, score=score)
        )
    
    return templates, interactions


def cmd_train(args):
    print("Training recommender system...")
    
    templates, interactions = generate_sample_data(
        num_templates=args.num_templates,
        num_users=args.num_users,
        num_interactions=args.num_interactions
    )
    
    recommender = HybridRecommender(
        embedding_weight=args.embedding_weight,
        mf_weight=args.mf_weight
    )
    
    recommender.add_templates(templates)
    recommender.add_interactions(interactions, train=True)
    
    print(f"✓ Trained on {len(interactions)} interactions")
    print(f"  - {len(recommender.mf_recommender.user_id_map)} users")
    print(f"  - {len(recommender.mf_recommender.item_id_map)} items")
    
    if args.user_id:
        print(f"\nTop {args.top_k} recommendations for {args.user_id}:")
        recs = recommender.get_recommendations(args.user_id, top_k=args.top_k)
        for i, rec in enumerate(recs, 1):
            print(f"{i}. {rec.template_id} - Score: {rec.score:.4f}")


def cmd_recommend(args):
    print("This requires a trained model. Use --train first or load from storage.")


def cmd_info(args):
    print("Hybrid Recommender System")
    print("=" * 50)
    print(f"Embedding weight: {args.embedding_weight}")
    print(f"MF weight: {args.mf_weight}")
    print(f"MF factors: {args.mf_factors}")


def main():
    parser = argparse.ArgumentParser(
        description="Hybrid Recommender System CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Train and get recommendations
  python cli.py train --user-id user_0 --top-k 5
  
  # Train with custom parameters
  python cli.py train --num-templates 30 --num-users 15
  
  # Show info
  python cli.py info
        """
    )
    
    parser.add_argument(
        '--embedding-weight',
        type=float,
        default=0.5,
        help='Weight for embedding similarity (default: 0.5)'
    )
    
    parser.add_argument(
        '--mf-weight',
        type=float,
        default=0.5,
        help='Weight for matrix factorization (default: 0.5)'
    )
    
    parser.add_argument(
        '--mf-factors',
        type=int,
        default=30,
        help='Number of latent factors (default: 30)'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    train_parser = subparsers.add_parser('train', help='Train the recommender')
    train_parser.add_argument('--num-templates', type=int, default=20)
    train_parser.add_argument('--num-users', type=int, default=10)
    train_parser.add_argument('--num-interactions', type=int, default=50)
    train_parser.add_argument('--user-id', type=str, help='Get recommendations for user')
    train_parser.add_argument('--top-k', type=int, default=5)
    
    recommend_parser = subparsers.add_parser('recommend', help='Get recommendations')
    recommend_parser.add_argument('user_id', help='User ID')
    recommend_parser.add_argument('--top-k', type=int, default=10)
    
    info_parser = subparsers.add_parser('info', help='Show system information')
    
    args = parser.parse_args()
    
    if args.command == 'train':
        cmd_train(args)
    elif args.command == 'recommend':
        cmd_recommend(args)
    elif args.command == 'info':
        cmd_info(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
