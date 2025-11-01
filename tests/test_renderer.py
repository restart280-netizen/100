"""Test template renderer functionality."""

import pytest
from datetime import datetime, date

from template_library.core.renderer import TemplateRenderer
from template_library.core.library import TemplateLibrary
from tests.fixtures.sample_data import (
    EMAIL_WELCOME_VALID_DATA,
    EMAIL_WELCOME_MINIMAL_DATA,
    EMAIL_WELCOME_INVALID_DATA,
    CONTRACT_EMPLOYMENT_VALID_DATA,
    CONTRACT_EMPLOYMENT_MINIMAL_DATA,
    CONTRACT_EMPLOYMENT_INVALID_DATA,
    NOTIFICATION_ALERT_VALID_DATA,
    NOTIFICATION_ALERT_MINIMAL_DATA,
    NOTIFICATION_ALERT_INVALID_DATA,
    EXPECTED_OUTPUTS,
    VALIDATION_ERRORS
)


class TestTemplateRenderer:
    """Test TemplateRenderer class."""

    def setup_method(self):
        """Set up test environment."""
        self.library = TemplateLibrary()
        self.renderer = TemplateRenderer(self.library)

    def test_renderer_initialization(self):
        """Test renderer initialization."""
        renderer = TemplateRenderer()
        assert renderer.library is not None
        
        renderer_with_lib = TemplateRenderer(self.library)
        assert renderer_with_lib.library == self.library

    def test_validate_parameters_valid_email_welcome(self):
        """Test parameter validation for valid email_welcome data."""
        result = self.renderer.validate_parameters("email_welcome", EMAIL_WELCOME_VALID_DATA)
        
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_parameters_minimal_email_welcome(self):
        """Test parameter validation for minimal email_welcome data."""
        result = self.renderer.validate_parameters("email_welcome", EMAIL_WELCOME_MINIMAL_DATA)
        
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_parameters_invalid_email_welcome(self):
        """Test parameter validation for invalid email_welcome data."""
        result = self.renderer.validate_parameters("email_welcome", EMAIL_WELCOME_INVALID_DATA)
        
        assert result.is_valid is False
        assert len(result.errors) > 0
        
        # Check for specific validation errors
        error_codes = [error.code for error in result.errors]
        assert "MIN_LENGTH" in error_codes  # user_name too short
        assert "MIN_LENGTH" in error_codes  # company empty
        assert "INVALID_CHOICE" in error_codes  # invalid plan
        assert "MIN_VALUE" in error_codes  # negative trial_days
        assert "INVALID_EMAIL" in error_codes  # invalid email

    def test_validate_parameters_valid_contract(self):
        """Test parameter validation for valid contract data."""
        result = self.renderer.validate_parameters("contract_employment", CONTRACT_EMPLOYMENT_VALID_DATA)
        
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_parameters_minimal_contract(self):
        """Test parameter validation for minimal contract data."""
        result = self.renderer.validate_parameters("contract_employment", CONTRACT_EMPLOYMENT_MINIMAL_DATA)
        
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_parameters_invalid_contract(self):
        """Test parameter validation for invalid contract data."""
        result = self.renderer.validate_parameters("contract_employment", CONTRACT_EMPLOYMENT_INVALID_DATA)
        
        assert result.is_valid is False
        assert len(result.errors) > 0
        
        # Check for specific validation errors
        error_codes = [error.code for error in result.errors]
        assert "INVALID_DATE" in error_codes
        assert "MIN_LENGTH" in error_codes
        assert "MIN_LENGTH" in error_codes
        assert "MIN_VALUE" in error_codes
        assert "MAX_VALUE" in error_codes
        assert "MIN_VALUE" in error_codes
        assert "MAX_VALUE" in error_codes

    def test_validate_parameters_valid_notification(self):
        """Test parameter validation for valid notification data."""
        result = self.renderer.validate_parameters("notification_alert", NOTIFICATION_ALERT_VALID_DATA)
        
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_parameters_minimal_notification(self):
        """Test parameter validation for minimal notification data."""
        result = self.renderer.validate_parameters("notification_alert", NOTIFICATION_ALERT_MINIMAL_DATA)
        
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_parameters_invalid_notification(self):
        """Test parameter validation for invalid notification data."""
        result = self.renderer.validate_parameters("notification_alert", NOTIFICATION_ALERT_INVALID_DATA)
        
        assert result.is_valid is False
        assert len(result.errors) > 0
        
        # Check for specific validation errors
        error_codes = [error.code for error in result.errors]
        assert "INVALID_CHOICE" in error_codes  # invalid alert_type
        assert "MIN_LENGTH" in error_codes  # title too short
        assert "MIN_LENGTH" in error_codes  # message too short
        assert "PATTERN_MISMATCH" in error_codes  # invalid alert_id pattern
        assert "INVALID_DATETIME" in error_codes  # invalid timestamp
        assert "INVALID_CHOICE" in error_codes  # invalid severity_color

    def test_validate_parameters_missing_required(self):
        """Test validation with missing required parameters."""
        result = self.renderer.validate_parameters("email_welcome", {})
        
        assert result.is_valid is False
        assert len(result.errors) >= 2  # user_name and company are required
        
        error_codes = [error.code for error in result.errors]
        assert "MISSING_REQUIRED" in error_codes

    def test_validate_parameters_unknown_template(self):
        """Test validation with unknown template."""
        result = self.renderer.validate_parameters("unknown_template", {})
        
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert result.errors[0].code == "TEMPLATE_NOT_FOUND"

    def test_render_email_welcome_success(self):
        """Test successful rendering of email_welcome template."""
        result = self.renderer.render("email_welcome", EMAIL_WELCOME_VALID_DATA)
        
        assert result["success"] is True
        assert result["content"] is not None
        assert result["error"] is None
        assert result["validation"]["is_valid"] is True
        
        # Check content contains expected elements
        content = result["content"]
        assert "Welcome to Acme Corp!" in content
        assert "John Doe" in content
        assert "premium plan" in content
        assert "support@acme.com" in content

    def test_render_email_welcome_minimal(self):
        """Test rendering email_welcome with minimal data."""
        result = self.renderer.render("email_welcome", EMAIL_WELCOME_MINIMAL_DATA)
        
        assert result["success"] is True
        assert result["content"] is not None
        
        content = result["content"]
        assert "Welcome to Tech Startup!" in content
        assert "Jane Smith" in content
        assert "basic plan" in content

    def test_render_contract_success(self):
        """Test successful rendering of contract template."""
        result = self.renderer.render("contract_employment", CONTRACT_EMPLOYMENT_VALID_DATA)
        
        assert result["success"] is True
        assert result["content"] is not None
        
        content = result["content"]
        assert "EMPLOYMENT AGREEMENT" in content
        assert "Tech Corp LLC" in content
        assert "John Michael Doe" in content
        assert "Software Engineer" in content
        assert "$95000.0" in content

    def test_render_notification_success(self):
        """Test successful rendering of notification template."""
        result = self.renderer.render("notification_alert", NOTIFICATION_ALERT_VALID_DATA)
        
        assert result["success"] is True
        assert result["content"] is not None
        
        content = result["content"]
        assert "🔔 ERROR ALERT" in content
        assert "Database Connection Failed" in content
        assert "critical 🔴" in content
        assert "DB-CONN-FAIL-123" in content

    def test_render_with_validation_error(self):
        """Test rendering with validation errors."""
        result = self.renderer.render("email_welcome", EMAIL_WELCOME_INVALID_DATA)
        
        assert result["success"] is False
        assert result["content"] is None
        assert result["error"] == "Parameter validation failed"
        assert result["validation"]["is_valid"] is False
        assert len(result["validation"]["errors"]) > 0

    def test_render_unknown_template(self):
        """Test rendering unknown template."""
        result = self.renderer.render("unknown_template", {})
        
        assert result["success"] is False
        assert result["content"] is None
        assert result["error"] == "Template 'unknown_template' not found"

    def test_render_without_validation(self):
        """Test rendering without validation (should still work)."""
        result = self.renderer.render("email_welcome", EMAIL_WELCOME_VALID_DATA, validate=False)
        
        assert result["success"] is True
        assert result["content"] is not None
        assert result["validation"] is None  # No validation when disabled

    def test_render_with_defaults(self):
        """Test rendering with validation and defaults."""
        result = self.renderer.render_with_defaults("email_welcome", EMAIL_WELCOME_MINIMAL_DATA)
        
        assert result["success"] is True
        assert result["validation"]["is_valid"] is True
        
        # Should include default values for optional parameters
        content = result["content"]
        assert "support@example.com" in content  # Default support email

    def test_get_template_schema(self):
        """Test getting JSON schema for template."""
        schema = self.renderer.get_template_schema("email_welcome")
        
        assert schema is not None
        assert schema["type"] == "object"
        assert "properties" in schema
        assert "required" in schema
        
        # Check specific properties
        properties = schema["properties"]
        assert "user_name" in properties
        assert "company" in properties
        assert "plan" in properties
        
        # Check required parameters
        required = schema["required"]
        assert "user_name" in required
        assert "company" in required
        assert "plan" in required
        assert "support_email" not in required  # Optional parameter

    def test_get_template_schema_unknown_template(self):
        """Test getting schema for unknown template."""
        schema = self.renderer.get_template_schema("unknown_template")
        assert schema is None

    def test_parameter_type_validation_string(self):
        """Test string type validation."""
        # Valid string
        result = self.renderer.validate_parameters("email_welcome", {"user_name": "John", "company": "Test", "plan": "basic"})
        assert result.is_valid is True
        
        # Invalid string type
        result = self.renderer.validate_parameters("email_welcome", {"user_name": 123, "company": "Test", "plan": "basic"})
        assert result.is_valid is False
        assert any(error.code == "INVALID_TYPE" for error in result.errors)

    def test_parameter_type_validation_integer(self):
        """Test integer type validation."""
        # Valid integer
        result = self.renderer.validate_parameters("email_welcome", {"user_name": "John", "company": "Test", "plan": "basic", "trial_days": 14})
        assert result.is_valid is True
        
        # Invalid integer type
        result = self.renderer.validate_parameters("email_welcome", {"user_name": "John", "company": "Test", "plan": "basic", "trial_days": "not_a_number"})
        assert result.is_valid is False

    def test_parameter_type_validation_boolean(self):
        """Test boolean type validation."""
        # Test with a template that has boolean parameters
        result = self.renderer.validate_parameters("contract_employment", CONTRACT_EMPLOYMENT_MINIMAL_DATA)
        assert result.is_valid is True
        
        # Add boolean parameter
        data_with_boolean = CONTRACT_EMPLOYMENT_MINIMAL_DATA.copy()
        data_with_boolean["bonus_available"] = True
        result = self.renderer.validate_parameters("contract_employment", data_with_boolean)
        assert result.is_valid is True

    def test_parameter_type_validation_list(self):
        """Test list type validation."""
        # Valid list
        data = EMAIL_WELCOME_VALID_DATA.copy()
        data["setup_tasks"] = ["task1", "task2"]
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is True
        
        # Invalid list type
        data = EMAIL_WELCOME_VALID_DATA.copy()
        data["setup_tasks"] = "not_a_list"
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is False

    def test_parameter_range_validation(self):
        """Test parameter range validation."""
        # Test min/max values for trial_days
        data = EMAIL_WELCOME_VALID_DATA.copy()
        data["trial_days"] = 400  # Over max_value (365)
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is False
        assert any(error.code == "MAX_VALUE" for error in result.errors)
        
        data["trial_days"] = -5  # Under min_value (0)
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is False
        assert any(error.code == "MIN_VALUE" for error in result.errors)

    def test_parameter_length_validation(self):
        """Test parameter length validation."""
        # Test string length validation
        data = EMAIL_WELCOME_MINIMAL_DATA.copy()
        data["user_name"] = "A"  # Too short (min_length: 2)
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is False
        assert any(error.code == "MIN_LENGTH" for error in result.errors)

    def test_parameter_pattern_validation(self):
        """Test parameter pattern validation."""
        # Test alert_id pattern validation
        data = NOTIFICATION_ALERT_MINIMAL_DATA.copy()
        data["alert_id"] = "invalid id with spaces"
        result = self.renderer.validate_parameters("notification_alert", data)
        assert result.is_valid is False
        assert any(error.code == "PATTERN_MISMATCH" for error in result.errors)

    def test_email_validation(self):
        """Test email format validation."""
        # Valid email
        data = EMAIL_WELCOME_MINIMAL_DATA.copy()
        data["support_email"] = "test@example.com"
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is True
        
        # Invalid email
        data["support_email"] = "invalid-email"
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is False
        assert any(error.code == "INVALID_EMAIL" for error in result.errors)

    def test_date_validation(self):
        """Test date validation."""
        # Valid date string
        data = EMAIL_WELCOME_MINIMAL_DATA.copy()
        data["join_date"] = "2024-01-15"
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is True
        
        # Invalid date
        data["join_date"] = "not-a-date"
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is False
        assert any(error.code == "INVALID_DATE" for error in result.errors)

    def test_datetime_validation(self):
        """Test datetime validation."""
        # Valid datetime string
        data = NOTIFICATION_ALERT_MINIMAL_DATA.copy()
        data["timestamp"] = "2024-01-15T10:30:00Z"
        result = self.renderer.validate_parameters("notification_alert", data)
        assert result.is_valid is True
        
        # Invalid datetime
        data["timestamp"] = "not-a-datetime"
        result = self.renderer.validate_parameters("notification_alert", data)
        assert result.is_valid is False
        assert any(error.code == "INVALID_DATETIME" for error in result.errors)

    def test_choices_validation(self):
        """Test choices validation."""
        # Valid choice
        data = EMAIL_WELCOME_MINIMAL_DATA.copy()
        data["plan"] = "premium"
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is True
        
        # Invalid choice
        data["plan"] = "invalid_plan"
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is False
        assert any(error.code == "INVALID_CHOICE" for error in result.errors)

    def test_warning_for_unknown_parameters(self):
        """Test warning generation for unknown parameters."""
        data = EMAIL_WELCOME_MINIMAL_DATA.copy()
        data["unknown_parameter"] = "some_value"
        
        result = self.renderer.validate_parameters("email_welcome", data)
        assert result.is_valid is True  # Should still be valid
        assert len(result.warnings) > 0
        assert any("Unknown parameter" in warning for warning in result.warnings)