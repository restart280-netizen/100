# Admin Metrics API Documentation

## Overview

The Admin Metrics API provides comprehensive endpoints for monitoring and exporting business metrics from the vacancy processing system. It includes summary statistics, CSV export functionality, and Prometheus integration.

## Base URL

```
http://localhost:8000/api/v1/metrics
```

## Authentication

All endpoints require authentication using the admin token. Include the token in the Authorization header:

```
Authorization: Bearer <admin-token>
```

## Endpoints

### 1. Metrics Summary

**GET** `/summary`

Get comprehensive metrics summary including vacancy processing, duplicate detection, notification delivery, and match statistics.

#### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `start_date` | string | No | ISO datetime filter (e.g., "2024-01-01T00:00:00") |
| `end_date` | string | No | ISO datetime filter (e.g., "2024-01-31T23:59:59") |
| `channel` | string | No | Filter by source channel (telegram, email, slack, discord) |
| `role_category` | string | No | Filter by role category (engineering, management, design, etc.) |

#### Response Schema

```json
{
  "vacancy_summary": {
    "total_processed": 1000,
    "spam_count": 50,
    "active_count": 950,
    "spam_rate": 5.0,
    "by_channel": [
      {
        "channel": "telegram",
        "count": 600,
        "spam_count": 30,
        "spam_rate": 5.0
      }
    ],
    "by_role_category": [
      {
        "role_category": "engineering",
        "count": 500,
        "spam_count": 25,
        "spam_rate": 5.0
      }
    ],
    "daily_trend": [
      {
        "date": "2024-01-01",
        "processed": 100,
        "spam": 5
      }
    ]
  },
  "duplicate_summary": {
    "total_processed": 1000,
    "duplicates_found": 100,
    "duplicate_rate": 10.0,
    "average_similarity": {
      "overall": 0.85,
      "title": 0.9,
      "company": 0.8,
      "location": 0.75
    }
  },
  "notification_summary": {
    "total_notifications": 800,
    "delivered_count": 750,
    "delivery_rate": 93.75,
    "by_status": [
      {
        "status": "delivered",
        "count": 750,
        "percentage": 93.75
      }
    ],
    "by_channel": [
      {
        "channel": "telegram",
        "count": 500,
        "delivered": 480,
        "failed": 10,
        "delivery_rate": 96.0
      }
    ]
  },
  "match_summary": {
    "total_matches": 600,
    "average_score": 0.75,
    "by_status": [
      {
        "status": "sent",
        "count": 400,
        "avg_score": 0.8,
        "percentage": 66.67
      }
    ],
    "score_distribution": [
      {
        "score_range": "high",
        "count": 200,
        "percentage": 33.33
      }
    ]
  },
  "generated_at": "2024-01-15T10:30:00.000Z"
}
```

#### Example Request

```bash
curl -X GET "http://localhost:8000/api/v1/metrics/summary?start_date=2024-01-01T00:00:00&end_date=2024-01-31T23:59:59&channel=telegram" \
  -H "Authorization: Bearer your-admin-token"
```

### 2. Export Metrics (POST)

**POST** `/export`

Export data from specified table as CSV. Supports streaming for large datasets.

#### Request Body

```json
{
  "table": "vacancies",
  "filters": {
    "start_date": "2024-01-01T00:00:00",
    "end_date": "2024-01-31T23:59:59",
    "channel": "telegram",
    "role_category": "engineering",
    "limit": 1000,
    "offset": 0
  }
}
```

#### Supported Tables

| Table | Description |
|-------|-------------|
| `vacancies` | Job postings and processing data |
| `vacancy_matches` | User-vacancy matching data |
| `dedup_keys` | Duplicate detection data |
| `notifications` | Notification delivery data |

#### Response

Returns a CSV file with appropriate headers:
```
Content-Type: text/csv; charset=utf-8
Content-Disposition: attachment; filename=vacancies_export_20240115_103000.csv
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/v1/metrics/export" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-admin-token" \
  -d '{
    "table": "vacancies",
    "filters": {
      "start_date": "2024-01-01T00:00:00",
      "limit": 1000
    }
  }' \
  --output vacancies_export.csv
```

### 3. Export Metrics (GET)

**GET** `/export/{table}`

Alternative GET endpoint for easier browser integration and external tools.

#### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `start_date` | string | No | ISO datetime filter |
| `end_date` | string | No | ISO datetime filter |
| `channel` | string | No | Filter by channel |
| `role_category` | string | No | Filter by role category |
| `limit` | integer | No | Max records (1-10000) |
| `offset` | integer | No | Records to skip |

#### Example Request

```bash
curl -X GET "http://localhost:8000/api/v1/metrics/export/vacancies?start_date=2024-01-01T00:00:00&limit=500" \
  -H "Authorization: Bearer your-admin-token" \
  --output vacancies_export.csv
```

### 4. Prometheus Metrics

**GET** `/prometheus`

Get Prometheus-formatted metrics for business KPIs. Only available when `METRICS_ENABLED=true`.

#### Response

```
# HELP vacancies_total Total number of vacancies processed
# TYPE vacancies_total counter
vacancies_total{service="admin-api",status="processed"} 1000

# HELP duplicates_total Total number of duplicates found
# TYPE duplicates_total counter
duplicates_total{service="admin-api"} 100

# HELP notifications_total Total number of notifications sent
# TYPE notifications_total counter
notifications_total{service="admin-api",status="sent"} 800

# HELP matches_total Total number of matches made
# TYPE matches_total counter
matches_total{service="admin-api",status="created"} 600
```

#### Example Request

```bash
curl -X GET "http://localhost:8000/api/v1/metrics/prometheus" \
  -H "Authorization: Bearer your-admin-token"
```

## Database Schema

### Vacancies Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Primary key |
| `title` | String | Job title |
| `company` | String | Company name |
| `location` | String | Job location |
| `salary_min` | Float | Minimum salary |
| `salary_max` | Float | Maximum salary |
| `currency` | String | Currency code |
| `role_category` | String | Role category |
| `channel` | String | Source channel |
| `is_active` | Boolean | Active status |
| `is_spam` | Boolean | Spam flag |
| `processed_at` | DateTime | Processing timestamp |
| `created_at` | DateTime | Creation timestamp |
| `updated_at` | DateTime | Update timestamp |

### Vacancy Matches Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Primary key |
| `vacancy_id` | Integer | Foreign key to vacancies |
| `user_id` | String | User identifier |
| `match_score` | Float | Confidence score (0-1) |
| `match_reasons` | JSON | Match reasons |
| `status` | String | Match status |
| `sent_at` | DateTime | Sent timestamp |
| `delivered_at` | DateTime | Delivery timestamp |
| `created_at` | DateTime | Creation timestamp |
| `updated_at` | DateTime | Update timestamp |

### Dedup Keys Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Primary key |
| `key_hash` | String | Deduplication hash |
| `vacancy_id` | Integer | Foreign key to vacancies |
| `title_similarity` | Float | Title similarity score |
| `company_similarity` | Float | Company similarity score |
| `location_similarity` | Float | Location similarity score |
| `overall_similarity` | Float | Overall similarity score |
| `is_duplicate` | Boolean | Duplicate flag |
| `duplicate_of_id` | Integer | ID of original vacancy |
| `created_at` | DateTime | Creation timestamp |
| `updated_at` | DateTime | Update timestamp |

### Notifications Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Primary key |
| `vacancy_match_id` | Integer | Foreign key to matches |
| `user_id` | String | User identifier |
| `channel` | String | Notification channel |
| `message_id` | String | External message ID |
| `status` | String | Notification status |
| `error_message` | Text | Error details |
| `retry_count` | Integer | Number of retries |
| `sent_at` | DateTime | Sent timestamp |
| `delivered_at` | DateTime | Delivery timestamp |
| `created_at` | DateTime | Creation timestamp |
| `updated_at` | DateTime | Update timestamp |

## Performance Considerations

### Database Indexing

The following indexes are recommended for optimal performance:

```sql
-- Vacancies table
CREATE INDEX idx_vacancies_created_at ON vacancies(created_at);
CREATE INDEX idx_vacancies_channel ON vacancies(channel);
CREATE INDEX idx_vacancies_role_category ON vacancies(role_category);
CREATE INDEX idx_vacancies_is_spam ON vacancies(is_spam);

-- Vacancy matches table
CREATE INDEX idx_vacancy_matches_created_at ON vacancy_matches(created_at);
CREATE INDEX idx_vacancy_matches_status ON vacancy_matches(status);
CREATE INDEX idx_vacancy_matches_user_id ON vacancy_matches(user_id);

-- Dedup keys table
CREATE INDEX idx_dedup_keys_created_at ON dedup_keys(created_at);
CREATE INDEX idx_dedup_keys_is_duplicate ON dedup_keys(is_duplicate);

-- Notifications table
CREATE INDEX idx_notifications_created_at ON notifications(created_at);
CREATE INDEX idx_notifications_status ON notifications(status);
CREATE INDEX idx_notifications_channel ON notifications(channel);
```

### Query Optimization

- Use date range filters to limit result sets
- Apply channel and role category filters when possible
- Limit export size using the `limit` parameter
- Use pagination (`offset` and `limit`) for large datasets

### Caching

Consider implementing Redis caching for frequently accessed metrics:

- Summary statistics (cache for 5-15 minutes)
- Daily trend data (cache for 1 hour)
- Channel/category breakdowns (cache for 30 minutes)

## Error Handling

### Common Error Responses

| Status Code | Error | Description |
|-------------|-------|-------------|
| 400 | Bad Request | Invalid parameters or table name |
| 401 | Unauthorized | Missing or invalid authentication |
| 404 | Not Found | Prometheus metrics disabled |
| 500 | Internal Error | Database or processing error |

### Error Response Format

```json
{
  "error": {
    "code": 500,
    "message": "Failed to generate metrics summary",
    "type": "internal_error"
  }
}
```

## Development

### Running Tests

```bash
# Install dependencies
pip install -r requirements.txt

# Run metrics tests
pytest tests/test_metrics.py -v

# Run with coverage
pytest tests/test_metrics.py --cov=services.api.routers.metrics --cov-report=html
```

### Sample Data Generation

Generate sample data for testing:

```bash
python scripts/sample_data.py
```

This creates:
- 1,000 vacancies
- 600 vacancy matches
- 200 deduplication keys
- 800 notifications

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `METRICS_ENABLED` | `true` | Enable Prometheus metrics |
| `METRICS_PORT` | `8001` | Prometheus metrics port |
| `ADMIN_TOKEN` | `dev-admin-token` | Admin authentication token |
| `DATABASE_URL` | `sqlite:///./admin.db` | Database connection string |

## Monitoring

### Prometheus Integration

The metrics endpoint exposes business KPIs that can be scraped by Prometheus:

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'admin-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/api/v1/metrics/prometheus'
    authorization:
      credentials: 'your-admin-token'
```

### Key Metrics to Monitor

- `vacancies_total`: Track vacancy processing volume
- `duplicates_total`: Monitor duplicate detection effectiveness
- `notifications_total`: Track notification delivery rates
- `delivery_rate_percentage`: Calculate from notification status breakdown
- `spam_rate_percentage`: Calculate from vacancy spam flags

### Alerting Rules

Example Prometheus alerting rules:

```yaml
groups:
  - name: admin-api-alerts
    rules:
      - alert: HighSpamRate
        expr: rate(vacancies_total{service="admin-api",status="spam"}[5m]) / rate(vacancies_total{service="admin-api"}[5m]) > 0.2
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High spam rate detected"
          
      - alert: LowDeliveryRate
        expr: rate(notifications_total{service="admin-api",status="delivered"}[5m]) / rate(notifications_total{service="admin-api"}[5m]) < 0.8
        for: 15m
        labels:
          severity: critical
        annotations:
          summary: "Low notification delivery rate"
```

## Security Considerations

- All endpoints require admin authentication
- CSV exports include sensitive data - ensure proper access controls
- Rate limiting recommended for export endpoints
- Consider IP whitelisting for production deployments
- Audit logging for all metrics access