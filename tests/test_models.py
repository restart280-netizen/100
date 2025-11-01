"""Test models for template library."""

import pytest
from datetime import datetime, date
from pydantic import ValidationError

from template_library.core.models import (
    ParameterDefinition,
    ParameterType,
    TemplateMetadata,
    ValidationResult,
    ValidationError as TemplateValidationError
)


class TestParameterDefinition:
    """Test ParameterDefinition model."""

    def test_minimal_parameter(self):
        """Test creating a minimal parameter definition."""
        param = ParameterDefinition(
            name="test_param",
            type=ParameterType.STRING,
            required=True
        )
        assert param.name == "test_param"
        assert param.type == ParameterType.STRING
        assert param.required is True
        assert param.default is None
        assert param.description is None

    def test_optional_parameter_with_default(self):
        """Test optional parameter with default value."""
        param = ParameterDefinition(
            name="optional_param",
            type=ParameterType.INTEGER,
            required=False,
            default=42
        )
        assert param.required is False
        assert param.default == 42

    def test_parameter_with_validation_rules(self):
        """Test parameter with validation rules."""
        param = ParameterDefinition(
            name="validated_param",
            type=ParameterType.STRING,
            required=True,
            min_length=5,
            max_length=50,
            pattern=r"^[A-Za-z\s]+$"
        )
        assert param.min_length == 5
        assert param.max_length == 50
        assert param.pattern == r"^[A-Za-z\s]+$"

    def test_parameter_with_choices(self):
        """Test parameter with choices constraint."""
        param = ParameterDefinition(
            name="choice_param",
            type=ParameterType.STRING,
            required=True,
            choices=["option1", "option2", "option3"]
        )
        assert param.choices == ["option1", "option2", "option3"]

    def test_invalid_choices_for_string_type(self):
        """Test that choices must match parameter type."""
        with pytest.raises(ValidationError) as exc_info:
            ParameterDefinition(
                name="invalid_param",
                type=ParameterType.STRING,
                required=True,
                choices=[1, 2, 3]  # Invalid: integers for string type
            )
        assert "All choices must be strings for string type" in str(exc_info.value)

    def test_invalid_choices_for_integer_type(self):
        """Test that choices must match parameter type."""
        with pytest.raises(ValidationError) as exc_info:
            ParameterDefinition(
                name="invalid_param",
                type=ParameterType.INTEGER,
                required=True,
                choices=["1", "2", "3"]  # Invalid: strings for integer type
            )
        assert "All choices must be integers for integer type" in str(exc_info.value)


class TestTemplateMetadata:
    """Test TemplateMetadata model."""

    def test_minimal_metadata(self):
        """Test creating minimal template metadata."""
        param = ParameterDefinition(
            name="param1",
            type=ParameterType.STRING,
            required=True
        )
        metadata = TemplateMetadata(
            name="test_template",
            description="A test template",
            category="test",
            parameters=[param]
        )
        assert metadata.name == "test_template"
        assert metadata.description == "A test template"
        assert metadata.category == "test"
        assert metadata.version == "1.0.0"
        assert len(metadata.parameters) == 1

    def test_complete_metadata(self):
        """Test creating complete template metadata."""
        params = [
            ParameterDefinition(
                name="required_param",
                type=ParameterType.STRING,
                required=True
            ),
            ParameterDefinition(
                name="optional_param",
                type=ParameterType.INTEGER,
                required=False,
                default=10
            )
        ]
        metadata = TemplateMetadata(
            name="complete_template",
            description="A complete template",
            category="example",
            version="2.0.0",
            parameters=params,
            tags=["example", "test"],
            usage_examples=[{"description": "Example", "parameters": {}}],
            recommender_config={"priority": "high"},
            rl_config={"reward_signals": ["click_rate"]}
        )
        assert metadata.name == "complete_template"
        assert metadata.version == "2.0.0"
        assert len(metadata.tags) == 2
        assert metadata.recommender_config is not None
        assert metadata.rl_config is not None

    def test_invalid_template_name(self):
        """Test validation of template name."""
        with pytest.raises(ValidationError) as exc_info:
            TemplateMetadata(
                name="invalid name!",  # Contains space and exclamation
                description="Test",
                category="test",
                parameters=[]
            )
        assert "must contain only alphanumeric characters" in str(exc_info.value)

    def test_get_parameter(self):
        """Test getting parameter by name."""
        param1 = ParameterDefinition(name="param1", type=ParameterType.STRING, required=True)
        param2 = ParameterDefinition(name="param2", type=ParameterType.INTEGER, required=False)
        metadata = TemplateMetadata(
            name="test_template",
            description="Test",
            category="test",
            parameters=[param1, param2]
        )
        
        found_param = metadata.get_parameter("param1")
        assert found_param is not None
        assert found_param.name == "param1"
        
        not_found = metadata.get_parameter("nonexistent")
        assert not_found is None

    def test_get_required_parameters(self):
        """Test getting only required parameters."""
        param1 = ParameterDefinition(name="param1", type=ParameterType.STRING, required=True)
        param2 = ParameterDefinition(name="param2", type=ParameterType.INTEGER, required=False)
        param3 = ParameterDefinition(name="param3", type=ParameterType.BOOLEAN, required=True)
        metadata = TemplateMetadata(
            name="test_template",
            description="Test",
            category="test",
            parameters=[param1, param2, param3]
        )
        
        required_params = metadata.get_required_parameters()
        assert len(required_params) == 2
        assert required_params[0].name == "param1"
        assert required_params[1].name == "param3"


class TestValidationResult:
    """Test ValidationResult model."""

    def test_initial_valid_result(self):
        """Test creating initial valid result."""
        result = ValidationResult(is_valid=True)
        assert result.is_valid is True
        assert len(result.errors) == 0
        assert len(result.warnings) == 0

    def test_add_error(self):
        """Test adding validation error."""
        result = ValidationResult(is_valid=True)
        result.add_error("test_param", "Test error", "TEST_ERROR", "invalid_value")
        
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert result.errors[0].parameter == "test_param"
        assert result.errors[0].message == "Test error"
        assert result.errors[0].code == "TEST_ERROR"
        assert result.errors[0].value == "invalid_value"

    def test_add_warning(self):
        """Test adding validation warning."""
        result = ValidationResult(is_valid=True)
        result.add_warning("Test warning")
        
        assert result.is_valid is True
        assert len(result.warnings) == 1
        assert result.warnings[0] == "Test warning"

    def test_multiple_errors_and_warnings(self):
        """Test adding multiple errors and warnings."""
        result = ValidationResult(is_valid=True)
        
        result.add_error("param1", "Error 1", "ERROR_1")
        result.add_error("param2", "Error 2", "ERROR_2")
        result.add_warning("Warning 1")
        result.add_warning("Warning 2")
        
        assert result.is_valid is False
        assert len(result.errors) == 2
        assert len(result.warnings) == 2


class TestValidationError:
    """Test ValidationError model."""

    def test_validation_error_creation(self):
        """Test creating validation error."""
        error = TemplateValidationError(
            parameter="test_param",
            message="Test error message",
            code="TEST_ERROR",
            value="invalid"
        )
        assert error.parameter == "test_param"
        assert error.message == "Test error message"
        assert error.code == "TEST_ERROR"
        assert error.value == "invalid"

    def test_validation_error_without_value(self):
        """Test creating validation error without value."""
        error = TemplateValidationError(
            parameter="test_param",
            message="Test error message",
            code="TEST_ERROR"
        )
        assert error.value is None