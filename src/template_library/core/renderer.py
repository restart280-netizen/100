"""Template renderer with parameter validation."""

import re
from datetime import datetime, date
from typing import Any, Dict, Optional
from email.utils import parseaddr
from jinja2 import Template, TemplateError

from .library import TemplateLibrary
from .models import (
    ParameterType,
    TemplateMetadata,
    ValidationResult,
    ValidationError
)


class TemplateRenderer:
    """Renders templates with parameter validation."""

    def __init__(self, library: Optional[TemplateLibrary] = None):
        """Initialize the renderer.
        
        Args:
            library: TemplateLibrary instance. If None, creates a new one.
        """
        self.library = library or TemplateLibrary()

    def validate_parameters(
        self, 
        template_name: str, 
        parameters: Dict[str, Any]
    ) -> ValidationResult:
        """Validate parameters against template metadata.
        
        Args:
            template_name: Name of the template
            parameters: Parameter values to validate
            
        Returns:
            ValidationResult with validation status and errors
        """
        result = ValidationResult(is_valid=True)
        
        # Get template metadata
        metadata = self.library.get_metadata(template_name)
        if not metadata:
            result.add_error(
                "template", 
                f"Template '{template_name}' not found or has no metadata", 
                "TEMPLATE_NOT_FOUND"
            )
            return result
        
        # Check required parameters
        for param_def in metadata.get_required_parameters():
            if param_def.name not in parameters:
                result.add_error(
                    param_def.name,
                    f"Required parameter '{param_def.name}' is missing",
                    "MISSING_REQUIRED"
                )
        
        # Validate each provided parameter
        for param_name, param_value in parameters.items():
            param_def = metadata.get_parameter(param_name)
                    if not param_def:
                        result.add_warning(f"Unknown parameter '{param_name}'")
                        continue

                    self._validate_single_parameter(param_def, param_value, result)
        
        return result

    def _validate_single_parameter(
        self, 
        param_def, 
        value: Any, 
        result: ValidationResult
    ) -> None:
        """Validate a single parameter against its definition."""
        # Type validation
        if not self._validate_type(param_def.type, value):
            result.add_error(
                param_def.name,
                f"Parameter '{param_def.name}' must be of type {param_def.type.value}",
                "INVALID_TYPE",
                value
            )
            return  # Skip further validation if type is wrong
        
        # Length validation for strings and lists
        if param_def.type in [ParameterType.STRING, ParameterType.LIST]:
            if param_def.min_length is not None and len(value) < param_def.min_length:
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' must have at least {param_def.min_length} characters/items",
                    "MIN_LENGTH",
                    value
                )
            
            if param_def.max_length is not None and len(value) > param_def.max_length:
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' must have at most {param_def.max_length} characters/items",
                    "MAX_LENGTH",
                    value
                )
        
        # Numeric range validation
        if param_def.type in [ParameterType.INTEGER, ParameterType.FLOAT]:
            if param_def.min_value is not None and value < param_def.min_value:
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' must be at least {param_def.min_value}",
                    "MIN_VALUE",
                    value
                )
            
            if param_def.max_value is not None and value > param_def.max_value:
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' must be at most {param_def.max_value}",
                    "MAX_VALUE",
                    value
                )
        
        # Pattern validation for strings
        if param_def.type == ParameterType.STRING and param_def.pattern:
            if not re.match(param_def.pattern, str(value)):
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' does not match required pattern",
                    "PATTERN_MISMATCH",
                    value
                )
        
        # Email validation
        if param_def.type == ParameterType.EMAIL:
            if not self._is_valid_email(str(value)):
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' must be a valid email address",
                    "INVALID_EMAIL",
                    value
                )
        
        # URL validation
        if param_def.type == ParameterType.URL:
            if not self._is_valid_url(str(value)):
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' must be a valid URL",
                    "INVALID_URL",
                    value
                )
        
        # Date validation
        if param_def.type == ParameterType.DATE:
            if not self._is_valid_date(value):
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' must be a valid date",
                    "INVALID_DATE",
                    value
                )
        
        # DateTime validation
        if param_def.type == ParameterType.DATETIME:
            if not self._is_valid_datetime(value):
                result.add_error(
                    param_def.name,
                    f"Parameter '{param_def.name}' must be a valid datetime",
                    "INVALID_DATETIME",
                    value
                )
        
        # Choices validation
        if param_def.choices and value not in param_def.choices:
            result.add_error(
                param_def.name,
                f"Parameter '{param_def.name}' must be one of {param_def.choices}",
                "INVALID_CHOICE",
                value
            )

    def _validate_type(self, param_type: ParameterType, value: Any) -> bool:
        """Validate that value matches the expected type."""
        if param_type == ParameterType.STRING:
            return isinstance(value, str)
        elif param_type == ParameterType.INTEGER:
            return isinstance(value, int) and not isinstance(value, bool)
        elif param_type == ParameterType.FLOAT:
            return isinstance(value, (int, float)) and not isinstance(value, bool)
        elif param_type == ParameterType.BOOLEAN:
            return isinstance(value, bool)
        elif param_type == ParameterType.EMAIL:
            return isinstance(value, str)
        elif param_type == ParameterType.DATE:
            return isinstance(value, (str, date, datetime))
        elif param_type == ParameterType.DATETIME:
            return isinstance(value, (str, datetime))
        elif param_type == ParameterType.URL:
            return isinstance(value, str)
        elif param_type == ParameterType.LIST:
            return isinstance(value, list)
        elif param_type == ParameterType.DICT:
            return isinstance(value, dict)
        return False

    def _is_valid_email(self, email: str) -> bool:
        """Validate email address format."""
        name, addr = parseaddr(email)
        if not addr:
            return False
        # Simple email regex
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, addr))

    def _is_valid_url(self, url: str) -> bool:
        """Validate URL format."""
        pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        return bool(re.match(pattern, url))

    def _is_valid_date(self, value: Any) -> bool:
        """Validate date value."""
        if isinstance(value, date):
            return True
        if isinstance(value, str):
            try:
                datetime.strptime(value, '%Y-%m-%d')
                return True
            except ValueError:
                pass
        return False

    def _is_valid_datetime(self, value: Any) -> bool:
        """Validate datetime value."""
        if isinstance(value, datetime):
            return True
        if isinstance(value, str):
            try:
                # Try ISO format first
                datetime.fromisoformat(value.replace('Z', '+00:00'))
                return True
            except ValueError:
                try:
                    # Try common formats
                    datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
                    return True
                except ValueError:
                    pass
        return False

    def render(
        self, 
        template_name: str, 
        parameters: Dict[str, Any],
        validate: bool = True
    ) -> Dict[str, Any]:
        """Render a template with parameters.
        
        Args:
            template_name: Name of the template to render
            parameters: Parameters to use for rendering
            validate: Whether to validate parameters before rendering
            
        Returns:
            Dictionary with rendered content and validation results
        """
        result = {
            "success": False,
            "content": None,
            "validation": None,
            "error": None
        }
        
        # Get template first to check if it exists
        template = self.library.get_template(template_name)
        if not template:
            result["error"] = f"Template '{template_name}' not found"
            return result
        
        # Validate parameters if requested
        if validate:
            validation_result = self.validate_parameters(template_name, parameters)
            result["validation"] = {
                "is_valid": validation_result.is_valid,
                "errors": [error.model_dump() for error in validation_result.errors],
                "warnings": validation_result.warnings
            }
            if not validation_result.is_valid:
                result["error"] = "Parameter validation failed"
                return result
        
        # Add default values for missing optional parameters
        metadata = self.library.get_metadata(template_name)
        if metadata:
            for param_def in metadata.parameters:
                if not param_def.required and param_def.name not in parameters:
                    if param_def.default is not None:
                        parameters[param_def.name] = param_def.default
        
        try:
            # Render template
            content = template.render(**parameters)
            result["success"] = True
            result["content"] = content
        except TemplateError as e:
            result["error"] = f"Template rendering error: {str(e)}"
        except Exception as e:
            result["error"] = f"Unexpected error: {str(e)}"
        
        return result

    def render_with_defaults(
        self, 
        template_name: str, 
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Render template with validation and default values."""
        return self.render(template_name, parameters, validate=True)

    def get_template_schema(self, template_name: str) -> Optional[Dict[str, Any]]:
        """Get JSON schema for template parameters."""
        metadata = self.library.get_metadata(template_name)
        if not metadata:
            return None
        
        schema = {
            "type": "object",
            "properties": {},
            "required": []
        }
        
        for param_def in metadata.parameters:
            prop_schema = self._parameter_to_json_schema(param_def)
            schema["properties"][param_def.name] = prop_schema
            
            if param_def.required:
                schema["required"].append(param_def.name)
        
        return schema

    def _parameter_to_json_schema(self, param_def) -> Dict[str, Any]:
        """Convert parameter definition to JSON schema."""
        schema = {"type": self._parameter_type_to_json_type(param_def.type)}
        
        if param_def.description:
            schema["description"] = param_def.description
        
        if param_def.default is not None:
            schema["default"] = param_def.default
        
        if param_def.min_length is not None:
            if param_def.type in [ParameterType.STRING, ParameterType.LIST]:
                schema["minLength"] = param_def.min_length
        
        if param_def.max_length is not None:
            if param_def.type in [ParameterType.STRING, ParameterType.LIST]:
                schema["maxLength"] = param_def.max_length
        
        if param_def.min_value is not None:
            if param_def.type in [ParameterType.INTEGER, ParameterType.FLOAT]:
                schema["minimum"] = param_def.min_value
        
        if param_def.max_value is not None:
            if param_def.type in [ParameterType.INTEGER, ParameterType.FLOAT]:
                schema["maximum"] = param_def.max_value
        
        if param_def.pattern:
            schema["pattern"] = param_def.pattern
        
        if param_def.choices:
            schema["enum"] = param_def.choices
        
        return schema

    def _parameter_type_to_json_type(self, param_type: ParameterType) -> str:
        """Convert parameter type to JSON schema type."""
        mapping = {
            ParameterType.STRING: "string",
            ParameterType.INTEGER: "integer",
            ParameterType.FLOAT: "number",
            ParameterType.BOOLEAN: "boolean",
            ParameterType.EMAIL: "string",
            ParameterType.DATE: "string",
            ParameterType.DATETIME: "string",
            ParameterType.URL: "string",
            ParameterType.LIST: "array",
            ParameterType.DICT: "object"
        }
        return mapping.get(param_type, "string")