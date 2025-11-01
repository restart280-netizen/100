#!/usr/bin/env python3
"""Example script demonstrating template library usage."""

from template_library import TemplateLibrary, TemplateRenderer


def main():
    """Demonstrate template library functionality."""
    print("=== Template Library Demo ===\n")
    
    # Initialize the library and renderer
    library = TemplateLibrary()
    renderer = TemplateRenderer(library)
    
    # Show available templates
    print("Available templates:")
    for template_name in library.list_templates():
        metadata = library.get_metadata(template_name)
        if metadata:
            print(f"  - {template_name}: {metadata.description} (Category: {metadata.category})")
        else:
            print(f"  - {template_name}: (No metadata)")
    print()
    
    # Example 1: Render welcome email
    print("=== Example 1: Welcome Email ===")
    email_params = {
        "user_name": "Alice Johnson",
        "company": "Tech Innovations Inc",
        "plan": "premium",
        "trial_days": 14,
        "setup_tasks": [
            "Complete your profile",
            "Set up two-factor authentication",
            "Join our community forum"
        ],
        "support_email": "support@techinnovations.com",
        "join_date": "2024-01-15"
    }
    
    email_result = renderer.render("email_welcome", email_params)
    if email_result["success"]:
        print("✅ Email rendered successfully!")
        print("Content preview:")
        lines = email_result["content"].split('\n')
        for line in lines[:10]:  # Show first 10 lines
            print(f"  {line}")
        if len(lines) > 10:
            print("  ...")
    else:
        print(f"❌ Failed to render email: {email_result['error']}")
        for error in email_result["validation"].errors:
            print(f"  Error: {error.message}")
    print()
    
    # Example 2: Render employment contract
    print("=== Example 2: Employment Contract ===")
    contract_params = {
        "start_date": "2024-02-01",
        "company_name": "Digital Solutions LLC",
        "company_type": "limited liability company",
        "jurisdiction": "California",
        "company_address": "123 Innovation Drive, San Francisco, CA 94105",
        "employee_name": "Bob Smith",
        "employee_address": "456 Tech Lane, Oakland, CA 94602",
        "job_title": "Senior Software Engineer",
        "job_duties": [
            "Design and implement scalable software solutions",
            "Lead code reviews and mentor junior developers",
            "Collaborate with product team on feature development"
        ],
        "salary": 125000.00,
        "salary_period": "year",
        "bonus_available": True,
        "bonus_percentage": 25.0,
        "benefits": [
            "Comprehensive health insurance",
            "401(k) with company matching",
            "Unlimited paid time off",
            "Professional development budget",
            "Stock options"
        ],
        "notice_period": 60,
        "work_hours": 40,
        "work_schedule": "week",
        "remote_work": True,
        "company_representative": "Carol Davis",
        "company_representative_title": "CEO"
    }
    
    contract_result = renderer.render("contract_employment", contract_params)
    if contract_result["success"]:
        print("✅ Contract rendered successfully!")
        print("Content preview:")
        lines = contract_result["content"].split('\n')
        for line in lines[:15]:  # Show first 15 lines
            print(f"  {line}")
        if len(lines) > 15:
            print("  ...")
    else:
        print(f"❌ Failed to render contract: {contract_result['error']}")
        for error in contract_result["validation"].errors:
            print(f"  Error: {error.message}")
    print()
    
    # Example 3: Render system alert
    print("=== Example 3: System Alert ===")
    alert_params = {
        "alert_type": "error",
        "title": "Database Connection Failed",
        "severity": "critical",
        "severity_color": "🔴",
        "message": "The primary database server is not responding to connection attempts. Automatic failover has been initiated.",
        "affected_services": ["user-service", "order-service", "payment-service"],
        "impact_details": "Users may experience intermittent errors when accessing account information and processing orders.",
        "recommended_actions": [
            "Verify database server status",
            "Check network connectivity to database cluster",
            "Monitor failover process",
            "Prepare incident response team"
        ],
        "technical_details": "Connection timeout after 30 seconds\nPrimary: db-primary.example.com:5432\nReplica: db-replica.example.com:5432\nAttempt: 3/3",
        "contact_info": [
            {
                "name": "On-call DBA",
                "email": "dba-oncall@company.com",
                "phone": "+1-555-0123"
            },
            {
                "name": "Infrastructure Lead",
                "email": "infra-lead@company.com"
            }
        ],
        "alert_id": "DB-CONN-FAIL-2024-001",
        "timestamp": "2024-01-15T10:30:00Z",
        "source": "monitoring-system"
    }
    
    alert_result = renderer.render("notification_alert", alert_params)
    if alert_result["success"]:
        print("✅ Alert rendered successfully!")
        print("Content:")
        print(alert_result["content"])
    else:
        print(f"❌ Failed to render alert: {alert_result['error']}")
        for error in alert_result["validation"].errors:
            print(f"  Error: {error.message}")
    print()
    
    # Example 4: Validation error demonstration
    print("=== Example 4: Validation Error Demo ===")
    invalid_params = {
        "user_name": "A",  # Too short
        "company": "",      # Empty
        "plan": "invalid",  # Invalid choice
        "trial_days": -5,   # Negative
        "support_email": "not-an-email"  # Invalid format
    }
    
    invalid_result = renderer.render("email_welcome", invalid_params)
    if not invalid_result["success"]:
        print("❌ Validation failed as expected:")
        for error in invalid_result["validation"]["errors"]:
            print(f"  • {error['parameter']}: {error['message']} ({error['code']})")
    print()
    
    # Example 5: Template schema
    print("=== Example 5: Template Schema ===")
    schema = renderer.get_template_schema("email_welcome")
    if schema:
        print("Email welcome template schema:")
        print(f"  Required parameters: {', '.join(schema['required'])}")
        print("  Optional parameters:")
        for param_name, param_schema in schema["properties"].items():
            if param_name not in schema["required"]:
                default = param_schema.get("default", "None")
                print(f"    - {param_name} ({param_schema['type']}, default: {default})")
    print()
    
    print("=== Demo Complete ===")


if __name__ == "__main__":
    main()