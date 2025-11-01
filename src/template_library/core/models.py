"""Pydantic models for template validation and metadata."""

from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator


class ParameterType(str, Enum):
    """Supported parameter types for validation."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    EMAIL = "email"
    DATE = "date"
    DATETIME = "datetime"
    URL = "url"
    LIST = "list"
    DICT = "dict"


class ParameterDefinition(BaseModel):
    """Definition of a template parameter with validation rules."""
    name: str = Field(..., description="Parameter name as used in template")
    type: ParameterType = Field(..., description="Parameter type for validation")
    required: bool = Field(True, description="Whether parameter is required")
    default: Optional[Any] = Field(None, description="Default value if not required")
    description: Optional[str] = Field(None, description="Parameter description")
    min_length: Optional[int] = Field(None, description="Minimum length for strings/lists")
    max_length: Optional[int] = Field(None, description="Maximum length for strings/lists")
    min_value: Optional[Union[int, float]] = Field(None, description="Minimum value for numbers")
    max_value: Optional[Union[int, float]] = Field(None, description="Maximum value for numbers")
    pattern: Optional[str] = Field(None, description="Regex pattern for strings")
    choices: Optional[List[Any]] = Field(None, description="Allowed choices")
    examples: Optional[List[Any]] = Field(None, description="Example values")

    @field_validator('choices')
    @classmethod
    def validate_choices(cls, v: Any, info: Any) -> Any:
        """Validate that choices are compatible with parameter type."""
        if v is not None:
            param_type = info.data.get('type')
            if param_type == ParameterType.STRING:
                if not all(isinstance(choice, str) for choice in v):
                    raise ValueError("All choices must be strings for string type")
            elif param_type == ParameterType.INTEGER:
                if not all(isinstance(choice, int) for choice in v):
                    raise ValueError("All choices must be integers for integer type")
            elif param_type == ParameterType.FLOAT:
                if not all(isinstance(choice, (int, float)) for choice in v):
                    raise ValueError("All choices must be numbers for float type")
        return v


class TemplateMetadata(BaseModel):
    """Metadata for a template including validation rules and usage info."""
    name: str = Field(..., description="Template name")
    description: str = Field(..., description="Template description")
    category: str = Field(..., description="Template category (e.g., 'email', 'contract', 'notification')")
    version: str = Field("1.0.0", description="Template version")
    parameters: List[ParameterDefinition] = Field(..., description="Template parameters")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    usage_examples: List[Dict[str, Any]] = Field(default_factory=list, description="Usage examples")
    recommender_config: Optional[Dict[str, Any]] = Field(None, description="Configuration for recommender system")
    rl_config: Optional[Dict[str, Any]] = Field(None, description="Configuration for reinforcement learning")
    created_at: Optional[str] = Field(None, description="Creation timestamp")
    updated_at: Optional[str] = Field(None, description="Last update timestamp")

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate template name format."""
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError("Template name must contain only alphanumeric characters, underscores, and hyphens")
        return v

    def get_parameter(self, name: str) -> Optional[ParameterDefinition]:
        """Get parameter definition by name."""
        for param in self.parameters:
            if param.name == name:
                return param
        return None

    def get_required_parameters(self) -> List[ParameterDefinition]:
        """Get list of required parameters."""
        return [param for param in self.parameters if param.required]


class ValidationError(BaseModel):
    """Single validation error."""
    parameter: str = Field(..., description="Parameter name")
    message: str = Field(..., description="Error message")
    code: str = Field(..., description="Error code")
    value: Any = Field(None, description="Invalid value")


class ValidationResult(BaseModel):
    """Result of parameter validation."""
    is_valid: bool = Field(..., description="Whether validation passed")
    errors: List[ValidationError] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")

    def add_error(self, parameter: str, message: str, code: str, value: Any = None) -> None:
        """Add a validation error."""
        self.errors.append(ValidationError(
            parameter=parameter,
            message=message,
            code=code,
            value=value
        ))
        self.is_valid = False

    def add_warning(self, warning: str) -> None:
        """Add a validation warning."""
        self.warnings.append(warning)