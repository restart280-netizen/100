#!/usr/bin/env python3
"""
CLI tool for managing and monitoring the notification system.
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add the project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from shared.notifications.dispatcher import NotificationDispatcher, VacancyMatch, NotificationStatus
from shared.notifications.config import NotificationConfig


async def add_sample_matches(dispatcher: NotificationDispatcher, count: int = 10):
    """Add sample vacancy matches for testing."""
    import random
    
    users = [12345, 67890, 11111, 22222, 33333]
    companies = ["Tech Corp", "StartupXYZ", "BigTech Inc", "Innovation Labs", "DataScience Co"]
    locations = ["Remote", "Moscow", "St. Petersburg", "Kazan", "Novosibirsk"]
    titles = [
        "Senior Python Developer",
        "Data Scientist", 
        "DevOps Engineer",
        "Frontend Developer",
        "Machine Learning Engineer",
        "Backend Developer",
        "Full Stack Developer",
        "Technical Lead"
    ]
    
    matches = []
    for i in range(count):
        match = VacancyMatch(
            id=i + 1,
            user_id=random.choice(users),
            vacancy_id=random.randint(1000, 9999),
            vacancy_title=random.choice(titles),
            vacancy_description=f"Great opportunity for a talented professional. Join our team and work on exciting projects with modern technologies.",
            vacancy_salary=f"{random.randint(80000, 250000)} RUB",
            vacancy_location=random.choice(locations),
            vacancy_company=random.choice(companies),
            match_score=random.uniform(0.7, 0.95),
            created_at=datetime.utcnow() - timedelta(minutes=random.randint(1, 60))
        )
        matches.append(match)
        
        # Store in Redis
        key = f"vacancy_match:{match.id}"
        await dispatcher.redis_client.hset(key, mapping={
            'id': str(match.id),
            'user_id': str(match.user_id),
            'vacancy_id': str(match.vacancy_id),
            'vacancy_title': match.vacancy_title,
            'vacancy_description': match.vacancy_description,
            'vacancy_salary': match.vacancy_salary,
            'vacancy_location': match.vacancy_location,
            'vacancy_company': match.vacancy_company,
            'match_score': str(match.match_score),
            'created_at': match.created_at.isoformat(),
            'retry_count': '0',
            'status': NotificationStatus.PENDING.value
        })
        
        # Add to pending queue
        await dispatcher.redis_client.lpush("pending_matches", str(match.id))
        
    print(f"Added {len(matches)} sample vacancy matches")
    return matches


async def show_metrics(dispatcher: NotificationDispatcher):
    """Display current notification metrics."""
    metrics = await dispatcher.get_metrics()
    
    print("\n📊 Notification Metrics")
    print("=" * 40)
    print(f"Total Processed: {metrics.total_processed}")
    print(f"Total Sent: {metrics.total_sent}")
    print(f"Total Failed: {metrics.total_failed}")
    print(f"Total Retries: {metrics.total_retries}")
    print(f"Telegram Rate Limits: {metrics.telegram_rate_limits}")
    print(f"Processing Time: {metrics.processing_time_ms:.2f}ms")
    
    if metrics.total_processed > 0:
        success_rate = (metrics.total_sent / metrics.total_processed) * 100
        print(f"Success Rate: {success_rate:.1f}%")


async def show_pending_matches(dispatcher: NotificationDispatcher):
    """Show pending vacancy matches."""
    matches = await dispatcher.get_pending_vacancy_matches(50)
    
    print(f"\n📋 Pending Matches ({len(matches)} total)")
    print("=" * 60)
    
    if not matches:
        print("No pending matches")
        return
        
    for match in matches[:10]:  # Show first 10
        print(f"ID: {match.id} | User: {match.user_id} | Score: {match.match_score:.1%}")
        print(f"   Title: {match.vacancy_title}")
        print(f"   Company: {match.vacancy_company} | Location: {match.vacancy_location}")
        print(f"   Created: {match.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print()


async def run_dispatch(dispatcher: NotificationDispatcher):
    """Run a single dispatch cycle."""
    print("🚀 Running notification dispatch...")
    metrics = await dispatcher.dispatch_notifications()
    
    print(f"\n✅ Dispatch Complete")
    print(f"Processed: {metrics.total_processed}")
    print(f"Sent: {metrics.total_sent}")
    print(f"Failed: {metrics.total_failed}")
    print(f"Time: {metrics.processing_time_ms:.2f}ms")


async def clear_redis(dispatcher: NotificationDispatcher):
    """Clear all notification data from Redis."""
    print("⚠️  This will clear all notification data from Redis.")
    confirm = input("Are you sure? (yes/no): ")
    
    if confirm.lower() == 'yes':
        # Clear all notification-related keys
        keys = await dispatcher.redis_client.keys("notification_*")
        keys += await dispatcher.redis_client.keys("vacancy_match:*")
        keys += await dispatcher.redis_client.keys("pending_matches")
        keys += await dispatcher.redis_client.keys("sent_notification:*")
        
        if keys:
            await dispatcher.redis_client.delete(*keys)
            print(f"Cleared {len(keys)} keys")
        else:
            print("No notification data found")
    else:
        print("Cancelled")


async def main():
    """CLI main function."""
    parser = argparse.ArgumentParser(description="Notification System CLI")
    parser.add_argument('--redis-url', default='redis://localhost:6379/0', 
                       help='Redis connection URL')
    parser.add_argument('--telegram-token', required=False,
                       help='Telegram bot token (required for dispatch)')
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Add sample data command
    subparsers.add_parser('add-samples', help='Add sample vacancy matches')
    
    # Metrics command
    subparsers.add_parser('metrics', help='Show notification metrics')
    
    # Show pending matches
    subparsers.add_parser('pending', help='Show pending vacancy matches')
    
    # Run dispatch
    subparsers.add_parser('dispatch', help='Run a single dispatch cycle')
    
    # Clear Redis
    subparsers.add_parser('clear', help='Clear all notification data from Redis')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
        
    # Create dispatcher
    dispatcher = NotificationDispatcher(
        redis_url=args.redis_url,
        telegram_bot_token=args.telegram_token or "dummy_token"
    )
    
    try:
        await dispatcher.initialize()
        
        if args.command == 'add-samples':
            await add_sample_matches(dispatcher)
        elif args.command == 'metrics':
            await show_metrics(dispatcher)
        elif args.command == 'pending':
            await show_pending_matches(dispatcher)
        elif args.command == 'dispatch':
            if not args.telegram_token:
                print("Error: --telegram-token is required for dispatch")
                sys.exit(1)
            await run_dispatch(dispatcher)
        elif args.command == 'clear':
            await clear_redis(dispatcher)
            
    finally:
        await dispatcher.close()


if __name__ == "__main__":
    asyncio.run(main())
