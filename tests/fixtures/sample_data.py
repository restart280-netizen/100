"""Test fixtures and sample data for template library tests."""

from datetime import datetime, date
from typing import Dict, Any


# Sample data for email_welcome template
EMAIL_WELCOME_VALID_DATA = {
    "user_name": "John Doe",
    "company": "Acme Corp",
    "plan": "premium",
    "trial_days": 14,
    "setup_tasks": ["Complete your profile", "Add a payment method", "Invite team members"],
    "support_email": "support@acme.com",
    "join_date": "2024-01-15",
    "billing_info": "Monthly billing"
}

EMAIL_WELCOME_MINIMAL_DATA = {
    "user_name": "Jane Smith",
    "company": "Tech Startup",
    "plan": "basic"
}

EMAIL_WELCOME_INVALID_DATA = {
    "user_name": "A",  # Too short
    "company": "",     # Empty
    "plan": "invalid", # Invalid choice
    "trial_days": -5,  # Negative value
    "support_email": "invalid-email"  # Invalid email
}


# Sample data for contract_employment template
CONTRACT_EMPLOYMENT_VALID_DATA = {
    "start_date": "2024-02-01",
    "company_name": "Tech Corp LLC",
    "company_type": "limited liability company",
    "jurisdiction": "California",
    "company_address": "123 Tech Blvd, San Francisco, CA 94105",
    "employee_name": "John Michael Doe",
    "employee_address": "456 Main St, Oakland, CA 94602",
    "job_title": "Software Engineer",
    "job_duties": [
        "Develop web applications",
        "Write unit tests",
        "Participate in code reviews",
        "Write technical documentation"
    ],
    "salary": 95000.0,
    "salary_period": "year",
    "bonus_available": True,
    "bonus_percentage": 20.0,
    "benefits": ["Health insurance", "401(k) plan", "Paid time off", "Professional development"],
    "notice_period": 30,
    "work_hours": 40,
    "work_schedule": "week",
    "remote_work": True,
    "company_representative": "Jane Smith",
    "company_representative_title": "CEO"
}

CONTRACT_EMPLOYMENT_MINIMAL_DATA = {
    "start_date": "2024-03-01",
    "company_name": "Simple Corp",
    "company_type": "corporation",
    "jurisdiction": "Delaware",
    "company_address": "100 Business Ave, Wilmington, DE 19801",
    "employee_name": "Bob Wilson",
    "employee_address": "200 Home St, Wilmington, DE 19802",
    "job_title": "Developer",
    "job_duties": ["Write code"],
    "salary": 60000.00,
    "salary_period": "year",
    "benefits": ["Health insurance"],
    "notice_period": 30,
    "work_hours": 40,
    "work_schedule": "week",
    "company_representative": "HR Manager",
    "company_representative_title": "HR Director"
}

CONTRACT_EMPLOYMENT_INVALID_DATA = {
    "start_date": "invalid-date",  # Invalid date
    "company_name": "A",  # Too short
    "employee_name": "",  # Empty
    "salary": -1000,  # Negative salary
    "bonus_percentage": 150,  # Over 100%
    "notice_period": 0,  # Too low
    "work_hours": 100,  # Too high
}


# Sample data for notification_alert template
NOTIFICATION_ALERT_VALID_DATA = {
    "alert_type": "error",
    "title": "Database Connection Failed",
    "severity": "critical",
    "severity_color": "🔴",
    "message": "The primary database server is not responding to connection attempts.",
    "affected_services": ["database", "api-gateway", "user-service"],
    "impact_details": "Users may experience login failures and data access issues.",
    "recommended_actions": [
        "Check database server status",
        "Verify network connectivity",
        "Initiate failover to backup"
    ],
    "technical_details": "Connection timeout after 30 seconds\nEndpoint: db-primary:5432\nAttempt: 3/3",
    "contact_info": [
        {
            "name": "DBA Team",
            "email": "dba@company.com",
            "phone": "+1-555-0123"
        }
    ],
    "alert_id": "DB-CONN-FAIL-123",
    "timestamp": "2024-01-15T10:30:00Z",
    "source": "monitoring-system"
}

NOTIFICATION_ALERT_MINIMAL_DATA = {
    "alert_type": "warning",
    "title": "High CPU Usage",
    "message": "CPU usage has exceeded 90% for more than 5 minutes.",
    "alert_id": "CPU-HIGH-456",
    "timestamp": "2024-01-15T14:45:00Z"
}

NOTIFICATION_ALERT_INVALID_DATA = {
    "alert_type": "invalid",  # Invalid choice
    "title": "AB",  # Too short
    "message": "Short",  # Too short
    "alert_id": "invalid id",  # Invalid pattern
    "timestamp": "not-a-datetime",  # Invalid datetime
    "severity_color": "❌"  # Invalid choice
}


# Expected output fragments for validation
EXPECTED_OUTPUTS = {
    "email_welcome_basic": [
        "Welcome to Acme Corp!",
        "Dear John Doe,",
        "premium plan",
        "support@acme.com"
    ],
    "email_welcome_minimal": [
        "Welcome to Tech Startup!",
        "Dear Jane Smith,",
        "basic plan"
    ],
    "contract_basic": [
        "EMPLOYMENT AGREEMENT",
        "Tech Corp LLC",
        "John Michael Doe",
        "Software Engineer",
        "$95,000.00"
    ],
    "notification_basic": [
        "🔔 ERROR ALERT",
        "Database Connection Failed",
        "🔴 critical",
        "DB-CONN-FAIL-123"
    ]
}


# Test edge cases
EDGE_CASE_DATA = {
    "empty_string": "",
    "max_length_string": "a" * 100,
    "zero_value": 0,
    "negative_value": -1,
    "boolean_true": True,
    "boolean_false": False,
    "empty_list": [],
    "single_item_list": ["item"],
    "nested_dict": {"key": "value", "nested": {"deep": "value"}}
}


# Validation error expectations
VALIDATION_ERRORS = {
    "missing_required": {
        "code": "MISSING_REQUIRED",
        "message_pattern": "Required parameter.*is missing"
    },
    "invalid_type": {
        "code": "INVALID_TYPE",
        "message_pattern": "must be of type"
    },
    "min_length": {
        "code": "MIN_LENGTH",
        "message_pattern": "must have at least"
    },
    "max_length": {
        "code": "MAX_LENGTH",
        "message_pattern": "must have at most"
    },
    "min_value": {
        "code": "MIN_VALUE",
        "message_pattern": "must be at least"
    },
    "max_value": {
        "code": "MAX_VALUE",
        "message_pattern": "must be at most"
    },
    "invalid_choice": {
        "code": "INVALID_CHOICE",
        "message_pattern": "must be one of"
    },
    "invalid_email": {
        "code": "INVALID_EMAIL",
        "message_pattern": "must be a valid email"
    },
    "invalid_date": {
        "code": "INVALID_DATE",
        "message_pattern": "must be a valid date"
    },
    "pattern_mismatch": {
        "code": "PATTERN_MISMATCH",
        "message_pattern": "does not match required pattern"
    }
}