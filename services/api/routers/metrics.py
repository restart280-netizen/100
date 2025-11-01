"""Metrics router for admin API."""

import csv
import io
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import StreamingResponse

from ..core.auth import verify_admin_token
from ..core.config import settings
from ..core.queries import MetricsQueries
from ..models.database import get_db
from ..schemas.metrics import (
    MetricsSummaryResponse,
    ExportRequest,
    ExportResponse,
    ExportFilters
)
from shared.logging import get_logger
from shared.metrics import get_metrics_collector

logger = get_logger(__name__)
metrics = get_metrics_collector()
router = APIRouter()


@router.get("/summary", response_model=MetricsSummaryResponse)
async def get_metrics_summary(
    start_date: Optional[datetime] = Query(None, description="Start date for metrics"),
    end_date: Optional[datetime] = Query(None, description="End date for metrics"),
    channel: Optional[str] = Query(None, description="Filter by channel"),
    role_category: Optional[str] = Query(None, description="Filter by role category"),
    db=Depends(get_db),
    _=Depends(verify_admin_token)
):
    """
    Get comprehensive metrics summary.
    
    This endpoint returns aggregated statistics for:
    - Vacancy processing (counts, duplicates, spam totals)
    - Notification delivery stats
    - Match statistics
    - Duplicate detection metrics
    
    All data can be filtered by date range, channel, and role category.
    """
    try:
        logger.info(
            "Generating metrics summary",
            start_date=start_date,
            end_date=end_date,
            channel=channel,
            role_category=role_category
        )
        
        # Get all summary statistics
        vacancy_summary = await MetricsQueries.get_vacancy_summary(
            db, start_date, end_date, channel, role_category
        )
        
        duplicate_summary = await MetricsQueries.get_duplicate_summary(
            db, start_date, end_date
        )
        
        notification_summary = await MetricsQueries.get_notification_summary(
            db, start_date, end_date, channel
        )
        
        match_summary = await MetricsQueries.get_match_summary(
            db, start_date, end_date
        )
        
        response = MetricsSummaryResponse(
            vacancy_summary=vacancy_summary,
            duplicate_summary=duplicate_summary,
            notification_summary=notification_summary,
            match_summary=match_summary
        )
        
        metrics.increment_http_requests("GET", "/metrics/summary", "200")
        
        return response
        
    except Exception as e:
        logger.error(
            "Failed to generate metrics summary",
            error=str(e),
            start_date=start_date,
            end_date=end_date
        )
        metrics.increment_http_requests("GET", "/metrics/summary", "500")
        metrics.increment_error_counter("metrics_summary_error")
        raise HTTPException(status_code=500, detail="Failed to generate metrics summary")


@router.post("/export", response_model=ExportResponse)
async def export_metrics(
    export_request: ExportRequest,
    db=Depends(get_db),
    _=Depends(verify_admin_token)
):
    """
    Export metrics data as CSV.
    
    This endpoint exports data from the specified table as a streaming CSV.
    Supports filtering by date range, channel, and role category.
    Large result sets are streamed efficiently.
    """
    try:
        logger.info(
            "Starting metrics export",
            table=export_request.table,
            filters=export_request.filters
        )
        
        # Extract filters
        filters = export_request.filters or ExportFilters()
        
        # Get total count for metadata
        data, headers = await MetricsQueries.get_export_data(
            db=db,
            table=export_request.table,
            start_date=filters.start_date,
            end_date=filters.end_date,
            channel=filters.channel,
            role_category=filters.role_category,
            limit=None,  # Get total count
            offset=0
        )
        
        total_records = len(data)
        
        # Apply limit if specified
        if filters.limit:
            data = data[:filters.limit]
        
        # Create CSV content
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=headers)
        writer.writeheader()
        writer.writerows(data)
        
        csv_content = output.getvalue()
        output.close()
        
        # Create streaming response
        response = StreamingResponse(
            io.StringIO(csv_content),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={export_request.table}_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv",
                "Content-Length": str(len(csv_content.encode('utf-8')))
            }
        )
        
        # Log export metadata
        export_response = ExportResponse(
            table=export_request.table,
            total_records=total_records,
            exported_records=len(data),
            filters=filters
        )
        
        logger.info(
            "Metrics export completed",
            table=export_request.table,
            total_records=total_records,
            exported_records=len(data),
            filters=filters
        )
        
        metrics.increment_http_requests("POST", "/metrics/export", "200")
        
        return response
        
    except ValueError as e:
        logger.error("Invalid export request", error=str(e))
        metrics.increment_http_requests("POST", "/metrics/export", "400")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(
            "Failed to export metrics",
            error=str(e),
            table=export_request.table
        )
        metrics.increment_http_requests("POST", "/metrics/export", "500")
        metrics.increment_error_counter("metrics_export_error")
        raise HTTPException(status_code=500, detail="Failed to export metrics")


@router.get("/export/{table}")
async def export_metrics_get(
    table: str,
    start_date: Optional[datetime] = Query(None, description="Start date for filtering"),
    end_date: Optional[datetime] = Query(None, description="End date for filtering"),
    channel: Optional[str] = Query(None, description="Filter by channel"),
    role_category: Optional[str] = Query(None, description="Filter by role category"),
    limit: Optional[int] = Query(None, ge=1, le=10000, description="Maximum records to export"),
    offset: int = Query(0, ge=0, description="Number of records to skip"),
    db=Depends(get_db),
    _=Depends(verify_admin_token)
):
    """
    Export metrics data as CSV using GET parameters.
    
    This is an alternative to the POST endpoint for easier integration
    with external tools and browsers.
    """
    try:
        # Validate table name
        valid_tables = ["vacancies", "vacancy_matches", "dedup_keys", "notifications"]
        if table not in valid_tables:
            raise HTTPException(status_code=400, detail=f"Invalid table. Must be one of: {valid_tables}")
        
        logger.info(
            "Starting metrics export via GET",
            table=table,
            start_date=start_date,
            end_date=end_date,
            channel=channel,
            role_category=role_category,
            limit=limit,
            offset=offset
        )
        
        # Get data
        data, headers = await MetricsQueries.get_export_data(
            db=db,
            table=table,
            start_date=start_date,
            end_date=end_date,
            channel=channel,
            role_category=role_category,
            limit=limit,
            offset=offset
        )
        
        # Create streaming CSV response
        def generate_csv():
            """Generator function for streaming CSV."""
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=headers)
            
            # Write header
            writer.writeheader()
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)
            
            # Write data rows
            for row in data:
                writer.writerow(row)
                yield output.getvalue()
                output.seek(0)
                output.truncate(0)
            
            output.close()
        
        response = StreamingResponse(
            generate_csv(),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={table}_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
            }
        )
        
        logger.info(
            "Metrics export via GET completed",
            table=table,
            records_exported=len(data)
        )
        
        metrics.increment_http_requests("GET", f"/metrics/export/{table}", "200")
        
        return response
        
    except Exception as e:
        logger.error(
            "Failed to export metrics via GET",
            error=str(e),
            table=table
        )
        metrics.increment_http_requests("GET", f"/metrics/export/{table}", "500")
        metrics.increment_error_counter("metrics_export_get_error")
        raise HTTPException(status_code=500, detail="Failed to export metrics")


@router.get("/prometheus")
async def get_prometheus_metrics(
    _=Depends(verify_admin_token)
):
    """
    Get Prometheus-style metrics for business data.
    
    This endpoint returns additional Prometheus metrics for business
    KPIs when METRICS_ENABLED is true.
    """
    if not settings.metrics_enabled:
        raise HTTPException(status_code=404, detail="Prometheus metrics are disabled")
    
    try:
        # Get the latest metrics from the registry
        from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
        
        # Generate the latest metrics in Prometheus format
        metrics_data = generate_latest(metrics.registry)
        
        response = Response(
            content=metrics_data,
            media_type=CONTENT_TYPE_LATEST
        )
        
        metrics.increment_http_requests("GET", "/metrics/prometheus", "200")
        
        return response
        
    except Exception as e:
        logger.error("Failed to generate Prometheus metrics", error=str(e))
        metrics.increment_http_requests("GET", "/metrics/prometheus", "500")
        metrics.increment_error_counter("prometheus_metrics_error")
        raise HTTPException(status_code=500, detail="Failed to generate Prometheus metrics")