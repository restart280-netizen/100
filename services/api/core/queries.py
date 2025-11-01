"""Database query utilities for metrics aggregation."""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy import func, and_, or_, desc, asc, cast, Integer
from sqlalchemy.sql import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.database import Vacancy, VacancyMatch, DedupKey, Notification


class MetricsQueries:
    """Query utilities for metrics aggregation."""
    
    @staticmethod
    async def get_vacancy_summary(
        db: AsyncSession,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel: Optional[str] = None,
        role_category: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get vacancy processing summary statistics.
        
        Args:
            db: Database session
            start_date: Start date for filtering
            end_date: End date for filtering
            channel: Filter by channel
            role_category: Filter by role category
            
        Returns:
            Dictionary with vacancy summary statistics
        """
        # Build base query conditions
        conditions = []
        
        if start_date:
            conditions.append(Vacancy.created_at >= start_date)
        if end_date:
            conditions.append(Vacancy.created_at <= end_date)
        if channel:
            conditions.append(Vacancy.channel == channel)
        if role_category:
            conditions.append(Vacancy.role_category == role_category)
        
        base_query = select(Vacancy)
        if conditions:
            base_query = base_query.where(and_(*conditions))
        
        # Total processed
        total_processed = await db.scalar(
            select(func.count()).select_from(base_query.subquery())
        )
        
        # Spam count
        spam_count = await db.scalar(
            select(func.count()).select_from(
                base_query.where(Vacancy.is_spam == True).subquery()
            )
        )
        
        # Active count
        active_count = await db.scalar(
            select(func.count()).select_from(
                base_query.where(Vacancy.is_active == True).subquery()
            )
        )
        
        # By channel
        channel_stats = await db.execute(
            select(
                Vacancy.channel,
                func.count(Vacancy.id).label('count'),
                func.sum(cast(Vacancy.is_spam, Integer)).label('spam_count')
            )
            .where(and_(*conditions) if conditions else True)
            .group_by(Vacancy.channel)
            .order_by(desc('count'))
        )
        
        # By role category
        role_stats = await db.execute(
            select(
                Vacancy.role_category,
                func.count(Vacancy.id).label('count'),
                func.sum(cast(Vacancy.is_spam, Integer)).label('spam_count')
            )
            .where(and_(*conditions) if conditions else True)
            .group_by(Vacancy.role_category)
            .order_by(desc('count'))
        )
        
        # Daily processing trend
        daily_stats = await db.execute(
            select(
                func.date(Vacancy.created_at).label('date'),
                func.count(Vacancy.id).label('processed'),
                func.sum(cast(Vacancy.is_spam, Integer)).label('spam')
            )
            .where(and_(*conditions) if conditions else True)
            .group_by(func.date(Vacancy.created_at))
            .order_by(desc('date'))
            .limit(30)  # Last 30 days
        )
        
        return {
            'total_processed': total_processed or 0,
            'spam_count': spam_count or 0,
            'active_count': active_count or 0,
            'spam_rate': round((spam_count or 0) / max(total_processed or 1, 1) * 100, 2),
            'by_channel': [
                {
                    'channel': row.channel,
                    'count': row.count,
                    'spam_count': row.spam_count or 0,
                    'spam_rate': round((row.spam_count or 0) / max(row.count, 1) * 100, 2)
                }
                for row in channel_stats
            ],
            'by_role_category': [
                {
                    'role_category': row.role_category,
                    'count': row.count,
                    'spam_count': row.spam_count or 0,
                    'spam_rate': round((row.spam_count or 0) / max(row.count, 1) * 100, 2)
                }
                for row in role_stats
            ],
            'daily_trend': [
                {
                    'date': row.date.isoformat() if row.date else None,
                    'processed': row.processed,
                    'spam': row.spam or 0
                }
                for row in daily_stats
            ]
        }
    
    @staticmethod
    async def get_duplicate_summary(
        db: AsyncSession,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get duplicate detection summary statistics.
        
        Args:
            db: Database session
            start_date: Start date for filtering
            end_date: End date for filtering
            
        Returns:
            Dictionary with duplicate summary statistics
        """
        conditions = []
        
        if start_date:
            conditions.append(DedupKey.created_at >= start_date)
        if end_date:
            conditions.append(DedupKey.created_at <= end_date)
        
        base_query = select(DedupKey)
        if conditions:
            base_query = base_query.where(and_(*conditions))
        
        # Total dedup keys processed
        total_processed = await db.scalar(
            select(func.count()).select_from(base_query.subquery())
        )
        
        # Duplicates found
        duplicates_found = await db.scalar(
            select(func.count()).select_from(
                base_query.where(DedupKey.is_duplicate == True).subquery()
            )
        )
        
        # Average similarity scores
        similarity_stats = await db.execute(
            select(
                func.avg(DedupKey.overall_similarity).label('avg_overall'),
                func.avg(DedupKey.title_similarity).label('avg_title'),
                func.avg(DedupKey.company_similarity).label('avg_company'),
                func.avg(DedupKey.location_similarity).label('avg_location')
            )
            .where(and_(*conditions, DedupKey.is_duplicate == True) if conditions else DedupKey.is_duplicate == True)
        )
        
        similarity_row = similarity_stats.first()
        
        return {
            'total_processed': total_processed or 0,
            'duplicates_found': duplicates_found or 0,
            'duplicate_rate': round((duplicates_found or 0) / max(total_processed or 1, 1) * 100, 2),
            'average_similarity': {
                'overall': round(float(similarity_row.avg_overall or 0), 3),
                'title': round(float(similarity_row.avg_title or 0), 3),
                'company': round(float(similarity_row.avg_company or 0), 3),
                'location': round(float(similarity_row.avg_location or 0), 3)
            }
        }
    
    @staticmethod
    async def get_notification_summary(
        db: AsyncSession,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get notification delivery summary statistics.
        
        Args:
            db: Database session
            start_date: Start date for filtering
            end_date: End date for filtering
            channel: Filter by notification channel
            
        Returns:
            Dictionary with notification summary statistics
        """
        conditions = []
        
        if start_date:
            conditions.append(Notification.created_at >= start_date)
        if end_date:
            conditions.append(Notification.created_at <= end_date)
        if channel:
            conditions.append(Notification.channel == channel)
        
        base_query = select(Notification)
        if conditions:
            base_query = base_query.where(and_(*conditions))
        
        # Total notifications
        total_notifications = await db.scalar(
            select(func.count()).select_from(base_query.subquery())
        )
        
        # By status
        status_stats = await db.execute(
            select(
                Notification.status,
                func.count(Notification.id).label('count')
            )
            .where(and_(*conditions) if conditions else True)
            .group_by(Notification.status)
            .order_by(desc('count'))
        )
        
        # By channel
        channel_stats = await db.execute(
            select(
                Notification.channel,
                func.count(Notification.id).label('count'),
                func.sum(cast(Notification.status == 'delivered', Integer)).label('delivered'),
                func.sum(cast(Notification.status == 'failed', Integer)).label('failed')
            )
            .where(and_(*conditions) if conditions else True)
            .group_by(Notification.channel)
            .order_by(desc('count'))
        )
        
        # Delivery rates
        delivered_count = sum(row.delivered or 0 for row in channel_stats)
        delivery_rate = round(delivered_count / max(total_notifications or 1, 1) * 100, 2)
        
        return {
            'total_notifications': total_notifications or 0,
            'delivered_count': delivered_count,
            'delivery_rate': delivery_rate,
            'by_status': [
                {
                    'status': row.status,
                    'count': row.count,
                    'percentage': round(row.count / max(total_notifications or 1, 1) * 100, 2)
                }
                for row in status_stats
            ],
            'by_channel': [
                {
                    'channel': row.channel,
                    'count': row.count,
                    'delivered': row.delivered or 0,
                    'failed': row.failed or 0,
                    'delivery_rate': round((row.delivered or 0) / max(row.count, 1) * 100, 2)
                }
                for row in channel_stats
            ]
        }
    
    @staticmethod
    async def get_match_summary(
        db: AsyncSession,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get vacancy matching summary statistics.
        
        Args:
            db: Database session
            start_date: Start date for filtering
            end_date: End date for filtering
            
        Returns:
            Dictionary with match summary statistics
        """
        conditions = []
        
        if start_date:
            conditions.append(VacancyMatch.created_at >= start_date)
        if end_date:
            conditions.append(VacancyMatch.created_at <= end_date)
        
        base_query = select(VacancyMatch)
        if conditions:
            base_query = base_query.where(and_(*conditions))
        
        # Total matches
        total_matches = await db.scalar(
            select(func.count()).select_from(base_query.subquery())
        )
        
        # By status
        status_stats = await db.execute(
            select(
                VacancyMatch.status,
                func.count(VacancyMatch.id).label('count'),
                func.avg(VacancyMatch.match_score).label('avg_score')
            )
            .where(and_(*conditions) if conditions else True)
            .group_by(VacancyMatch.status)
            .order_by(desc('count'))
        )
        
        # Score distribution
        score_distribution = await db.execute(
            select(
                func.case(
                    (VacancyMatch.match_score >= 0.8, "high"),
                    (VacancyMatch.match_score >= 0.6, "medium"),
                    (VacancyMatch.match_score >= 0.4, "low"),
                    else_="very_low"
                ).label('score_range'),
                func.count(VacancyMatch.id).label('count')
            )
            .where(and_(*conditions, VacancyMatch.match_score.isnot(None)) if conditions else VacancyMatch.match_score.isnot(None))
            .group_by(
                func.case(
                    (VacancyMatch.match_score >= 0.8, "high"),
                    (VacancyMatch.match_score >= 0.6, "medium"),
                    (VacancyMatch.match_score >= 0.4, "low"),
                    else_="very_low"
                )
            )
            .order_by(desc('count'))
        )
        
        # Average match score
        avg_score_result = await db.execute(
            select(func.avg(VacancyMatch.match_score))
            .where(and_(*conditions, VacancyMatch.match_score.isnot(None)) if conditions else VacancyMatch.match_score.isnot(None))
        )
        avg_score = avg_score_result.scalar()
        
        return {
            'total_matches': total_matches or 0,
            'average_score': round(float(avg_score or 0), 3),
            'by_status': [
                {
                    'status': row.status,
                    'count': row.count,
                    'avg_score': round(float(row.avg_score or 0), 3),
                    'percentage': round(row.count / max(total_matches or 1, 1) * 100, 2)
                }
                for row in status_stats
            ],
            'score_distribution': [
                {
                    'score_range': row.score_range,
                    'count': row.count,
                    'percentage': round(row.count / max(total_matches or 1, 1) * 100, 2)
                }
                for row in score_distribution
            ]
        }
    
    @staticmethod
    async def get_export_data(
        db: AsyncSession,
        table: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel: Optional[str] = None,
        role_category: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Tuple[List[Dict[str, Any]], List[str]]:
        """
        Get data for CSV export.
        
        Args:
            db: Database session
            table: Table name to export
            start_date: Start date for filtering
            end_date: End date for filtering
            channel: Filter by channel
            role_category: Filter by role category
            limit: Maximum number of records to return
            offset: Number of records to skip
            
        Returns:
            Tuple of (data, headers)
        """
        # Map table names to models and column mappings
        table_configs = {
            'vacancies': {
                'model': Vacancy,
                'columns': [
                    'id', 'title', 'company', 'location', 'salary_min', 'salary_max',
                    'currency', 'role_category', 'channel', 'is_active', 'is_spam',
                    'processed_at', 'created_at', 'updated_at'
                ],
                'date_column': 'created_at'
            },
            'vacancy_matches': {
                'model': VacancyMatch,
                'columns': [
                    'id', 'vacancy_id', 'user_id', 'match_score', 'status',
                    'sent_at', 'delivered_at', 'created_at', 'updated_at'
                ],
                'date_column': 'created_at'
            },
            'dedup_keys': {
                'model': DedupKey,
                'columns': [
                    'id', 'key_hash', 'vacancy_id', 'title_similarity',
                    'company_similarity', 'location_similarity', 'overall_similarity',
                    'is_duplicate', 'duplicate_of_id', 'created_at', 'updated_at'
                ],
                'date_column': 'created_at'
            },
            'notifications': {
                'model': Notification,
                'columns': [
                    'id', 'vacancy_match_id', 'user_id', 'channel', 'message_id',
                    'status', 'error_message', 'retry_count', 'sent_at',
                    'delivered_at', 'created_at', 'updated_at'
                ],
                'date_column': 'created_at'
            }
        }
        
        if table not in table_configs:
            raise ValueError(f"Unsupported table: {table}")
        
        config = table_configs[table]
        model = config['model']
        columns = config['columns']
        date_column = config['date_column']
        
        # Build query conditions
        conditions = []
        
        if start_date:
            conditions.append(getattr(model, date_column) >= start_date)
        if end_date:
            conditions.append(getattr(model, date_column) <= end_date)
        
        # Add table-specific filters
        if table == 'vacancies':
            if channel:
                conditions.append(model.channel == channel)
            if role_category:
                conditions.append(model.role_category == role_category)
        elif table == 'notifications':
            if channel:
                conditions.append(model.channel == channel)
        
        # Build query
        query = select(*[getattr(model, col) for col in columns])
        if conditions:
            query = query.where(and_(*conditions))
        query = query.order_by(desc(getattr(model, date_column)))
        
        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)
        
        # Execute query
        result = await db.execute(query)
        rows = result.all()
        
        # Convert to list of dictionaries
        data = []
        for row in rows:
            row_dict = {}
            for i, col in enumerate(columns):
                value = row[i]
                # Format datetime values
                if isinstance(value, datetime):
                    value = value.isoformat()
                # Handle None values
                elif value is None:
                    value = ''
                row_dict[col] = value
            data.append(row_dict)
        
        return data, columns