"""Enhanced input validation with security-focused validators."""
import os
import re
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, validator
from pydantic_core import ValidationError


class SecurityValidationError(Exception):
    """Custom exception for security validation failures."""
    pass


class SecureBaseModel(BaseModel):
    """Base model with security-focused validation methods."""

    class Config:
        str_strip_whitespace = True
        validate_assignment = True

    @classmethod
    def secure_validate(cls, data: Dict[str, Any]) -> "SecureBaseModel":
        """Validate with security error handling."""
        try:
            return cls(**data)
        except ValidationError as e:
            # Sanitize error messages to prevent information leakage
            sanitized_errors = []
            for error in e.errors():
                sanitized_error = {
                    "field": str(error["loc"][0]) if error["loc"] else "unknown",
                    "message": "Invalid input format"
                }
                sanitized_errors.append(sanitized_error)
            raise SecurityValidationError(f"Validation failed: {sanitized_errors}")


class SecureChatRequest(SecureBaseModel):
    """Secure chat request with input validation."""
    
    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="Chat message content"
    )
    session_id: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="Session identifier"
    )

    @validator('message')
    def validate_message(cls, v: str) -> str:
        """Validate message content for security."""
        # Check for potential injection patterns
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',  # XSS
            r'javascript:',  # JavaScript protocol
            r'on\w+\s*=',  # Event handlers
            r'eval\s*\(',  # eval() function
            r'exec\s*\(',  # exec() function
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise SecurityValidationError("Message contains potentially dangerous content")
        
        # Check for excessive repeated characters (DoS prevention)
        if len(set(v)) < 3 and len(v) > 50:
            raise SecurityValidationError("Message format is suspicious")
        
        return v.strip()

    @validator('session_id')
    def validate_session_id(cls, v: Optional[str]) -> Optional[str]:
        """Validate session ID format."""
        if v is None:
            return v
        
        # Allow only alphanumeric, hyphens, and underscores
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise SecurityValidationError("Invalid session ID format")
        
        return v


class SecureFileUpload(SecureBaseModel):
    """Secure file upload metadata validation."""
    
    filename: str = Field(..., description="Original filename")
    content_type: str = Field(..., description="MIME content type")
    size_bytes: int = Field(..., ge=0, le=100 * 1024 * 1024, description="File size in bytes (max 100MB)")
    
    # Allowed file extensions
    ALLOWED_EXTENSIONS = {'.txt', '.pdf', '.doc', '.docx', '.png', '.jpg', '.jpeg', '.gif'}
    ALLOWED_MIME_TYPES = {
        'text/plain', 'application/pdf', 'application/msword',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'image/png', 'image/jpeg', 'image/gif'
    }

    @validator('filename')
    def validate_filename(cls, v: str) -> str:
        """Validate filename for path traversal and injection."""
        # Prevent path traversal
        if '..' in v or '/' in v or '\\' in v:
            raise SecurityValidationError("Invalid filename format")
        
        # Check file extension
        file_ext = os.path.splitext(v)[1].lower()
        if file_ext not in cls.ALLOWED_EXTENSIONS:
            raise SecurityValidationError(f"File extension {file_ext} not allowed")
        
        # Check for dangerous characters
        dangerous_chars = ['<', '>', ':', '"', '|', '?', '*', '\0']
        if any(char in v for char in dangerous_chars):
            raise SecurityValidationError("Filename contains invalid characters")
        
        return v

    @validator('content_type')
    def validate_content_type(cls, v: str) -> str:
        """Validate MIME content type."""
        if v not in cls.ALLOWED_MIME_TYPES:
            raise SecurityValidationError(f"Content type {v} not allowed")
        return v


class SecureAPIKeyRequest(SecureBaseModel):
    """Secure API key validation."""
    
    api_key: str = Field(..., min_length=16, max_length=256, description="API authentication key")

    @validator('api_key')
    def validate_api_key(cls, v: str) -> str:
        """Validate API key format."""
        # Basic format validation - adjust based on your API key scheme
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise SecurityValidationError("Invalid API key format")
        
        return v


class SecureAdminAction(SecureBaseModel):
    """Secure admin action validation."""
    
    action: str = Field(..., description="Admin action to perform")
    target_id: Optional[str] = Field(None, description="Target resource ID")
    parameters: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Action parameters")

    ALLOWED_ACTIONS = {
        'delete_user', 'ban_user', 'update_permissions', 
        'clear_cache', 'export_logs', 'system_maintenance'
    }

    @validator('action')
    def validate_action(cls, v: str) -> str:
        """Validate admin action."""
        if v not in cls.ALLOWED_ACTIONS:
            raise SecurityValidationError(f"Action '{v}' not allowed")
        return v

    @validator('target_id')
    def validate_target_id(cls, v: Optional[str]) -> Optional[str]:
        """Validate target ID format."""
        if v is None:
            return v
        
        # Allow only UUID or alphanumeric IDs
        if not re.match(r'^[a-zA-Z0-9-]+$', v):
            raise SecurityValidationError("Invalid target ID format")
        
        return v


class InputSanitizer:
    """Utility class for input sanitization."""

    @staticmethod
    def sanitize_string(value: str, max_length: int = 1000) -> str:
        """Sanitize string input."""
        if not isinstance(value, str):
            raise SecurityValidationError("Input must be a string")
        
        # Remove null bytes and control characters
        sanitized = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', value)
        
        # Trim to max length
        sanitized = sanitized[:max_length]
        
        # Strip whitespace
        sanitized = sanitized.strip()
        
        return sanitized

    @staticmethod
    def sanitize_email(email: str) -> str:
        """Sanitize and validate email address."""
        email = InputSanitizer.sanitize_string(email, 254)
        
        # Basic email validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise SecurityValidationError("Invalid email format")
        
        return email.lower()

    @staticmethod
    def sanitize_phone(phone: str) -> str:
        """Sanitize phone number."""
        phone = InputSanitizer.sanitize_string(phone, 20)
        
        # Keep only digits, plus, hyphens, and parentheses
        phone = re.sub(r'[^\d\-\+\(\)\s]', '', phone)
        
        return phone

    @staticmethod
    def validate_json_payload(payload: Dict[str, Any], max_keys: int = 100) -> bool:
        """Validate JSON payload for security."""
        if not isinstance(payload, dict):
            raise SecurityValidationError("Payload must be a JSON object")
        
        # Check for excessive keys (potential DoS)
        if len(payload) > max_keys:
            raise SecurityValidationError(f"Payload exceeds maximum allowed keys ({max_keys})")
        
        # Check for deeply nested structures (potential DoS)
        max_depth = 10
        def check_depth(obj, current_depth=0):
            if current_depth > max_depth:
                raise SecurityValidationError(f"Payload exceeds maximum depth ({max_depth})")
            if isinstance(obj, dict):
                for value in obj.values():
                    check_depth(value, current_depth + 1)
            elif isinstance(obj, list):
                for item in obj:
                    check_depth(item, current_depth + 1)
        
        check_depth(payload)
        
        return True