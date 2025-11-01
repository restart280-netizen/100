"""Comprehensive audit logging for security-sensitive operations."""
import json
from datetime import datetime
from typing import Any, Dict, Optional, Union
from enum import Enum

from fastapi import Request, Response
from loguru import logger
from pydantic import BaseModel

from app.security.secrets import secrets_manager


class AuditEventType(str, Enum):
    """Types of audit events."""
    
    # Authentication events
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    LOGOUT = "logout"
    TOKEN_ISSUED = "token_issued"
    TOKEN_VERIFIED = "token_verified"
    TOKEN_INVALID = "token_invalid"
    
    # Authorization events
    PERMISSION_GRANTED = "permission_granted"
    PERMISSION_DENIED = "permission_denied"
    ADMIN_ACCESS = "admin_access"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    
    # Data operations
    DATA_READ = "data_read"
    DATA_CREATED = "data_created"
    DATA_UPDATED = "data_updated"
    DATA_DELETED = "data_deleted"
    DATA_EXPORT = "data_export"
    
    # File operations
    FILE_UPLOADED = "file_uploaded"
    FILE_DOWNLOADED = "file_downloaded"
    FILE_DELETED = "file_deleted"
    VIRUS_DETECTED = "virus_detected"
    
    # Security events
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    VALIDATION_FAILURE = "validation_failure"
    SECURITY_VIOLATION = "security_violation"
    
    # System events
    SYSTEM_STARTUP = "system_startup"
    SYSTEM_SHUTDOWN = "system_shutdown"
    CONFIGURATION_CHANGE = "configuration_change"
    ERROR_OCCURRED = "error_occurred"


class AuditEvent(BaseModel):
    """Audit event model."""
    
    timestamp: datetime
    event_type: AuditEventType
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    resource: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    severity: str = "INFO"  # INFO, WARNING, ERROR, CRITICAL
    success: bool = True
    error_message: Optional[str] = None


class AuditLogger:
    """Centralized audit logging system."""

    def __init__(self):
        self.log_file = "audit.log"
        self._initialized = False

    async def initialize(self):
        """Initialize audit logging system."""
        try:
            # Configure audit logger with structured output
            logger.add(
                self.log_file,
                format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {message}",
                rotation="100 MB",
                retention="30 days",
                filter=lambda record: "audit" in record["extra"]
            )
            self._initialized = True
            logger.info("Audit logging system initialized")
        except Exception as e:
            logger.error(f"Failed to initialize audit logging: {e}")

    def log_event(self, event: AuditEvent):
        """Log an audit event."""
        if not self._initialized:
            logger.warning("Audit logger not initialized, event not logged")
            return

        try:
            # Create audit log entry
            audit_data = {
                "timestamp": event.timestamp.isoformat(),
                "event_type": event.event_type.value,
                "user_id": event.user_id,
                "session_id": event.session_id,
                "ip_address": event.ip_address,
                "user_agent": event.user_agent,
                "endpoint": event.endpoint,
                "method": event.method,
                "resource": event.resource,
                "details": event.details,
                "severity": event.severity,
                "success": event.success,
                "error_message": event.error_message
            }

            # Log with structured format
            audit_logger = logger.bind(audit=True)
            audit_logger.info(json.dumps(audit_data, default=str))

            # Also log to regular logger for critical events
            if event.severity in ["ERROR", "CRITICAL"]:
                logger.error(f"Audit Event - {event.event_type.value}: {event.error_message or 'No error message'}")

        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")

    def log_authentication_event(
        self,
        event_type: AuditEventType,
        user_id: Optional[str] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        request: Optional[Request] = None
    ):
        """Log authentication-related events."""
        self.log_event(AuditEvent(
            timestamp=datetime.utcnow(),
            event_type=event_type,
            user_id=user_id,
            ip_address=self._get_client_ip(request),
            user_agent=self._get_user_agent(request),
            success=success,
            error_message=error_message,
            severity="ERROR" if not success else "INFO"
        ))

    def log_authorization_event(
        self,
        event_type: AuditEventType,
        user_id: str,
        resource: str,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None
    ):
        """Log authorization-related events."""
        self.log_event(AuditEvent(
            timestamp=datetime.utcnow(),
            event_type=event_type,
            user_id=user_id,
            ip_address=self._get_client_ip(request),
            user_agent=self._get_user_agent(request),
            endpoint=str(request.url) if request else None,
            method=request.method if request else None,
            resource=resource,
            details=details,
            success=success,
            severity="WARNING" if not success else "INFO"
        ))

    def log_data_operation(
        self,
        event_type: AuditEventType,
        user_id: str,
        resource: str,
        details: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None
    ):
        """Log data operation events."""
        self.log_event(AuditEvent(
            timestamp=datetime.utcnow(),
            event_type=event_type,
            user_id=user_id,
            ip_address=self._get_client_ip(request),
            user_agent=self._get_user_agent(request),
            endpoint=str(request.url) if request else None,
            method=request.method if request else None,
            resource=resource,
            details=details,
            success=True,
            severity="INFO"
        ))

    def log_security_event(
        self,
        event_type: AuditEventType,
        details: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None,
        severity: str = "WARNING"
    ):
        """Log security-related events."""
        self.log_event(AuditEvent(
            timestamp=datetime.utcnow(),
            event_type=event_type,
            ip_address=self._get_client_ip(request),
            user_agent=self._get_user_agent(request),
            endpoint=str(request.url) if request else None,
            method=request.method if request else None,
            details=details,
            severity=severity,
            success=False if severity in ["ERROR", "CRITICAL"] else True
        ))

    def log_file_operation(
        self,
        event_type: AuditEventType,
        user_id: str,
        filename: str,
        file_size: Optional[int] = None,
        virus_detected: Optional[str] = None,
        request: Optional[Request] = None
    ):
        """Log file operation events."""
        details = {"filename": filename}
        if file_size is not None:
            details["file_size"] = file_size
        if virus_detected:
            details["virus_detected"] = virus_detected

        self.log_event(AuditEvent(
            timestamp=datetime.utcnow(),
            event_type=event_type,
            user_id=user_id,
            ip_address=self._get_client_ip(request),
            user_agent=self._get_user_agent(request),
            endpoint=str(request.url) if request else None,
            method=request.method if request else None,
            resource=filename,
            details=details,
            success=virus_detected is None,
            severity="ERROR" if virus_detected else "INFO",
            error_message=f"Virus detected: {virus_detected}" if virus_detected else None
        ))

    def _get_client_ip(self, request: Optional[Request]) -> Optional[str]:
        """Extract client IP address from request."""
        if not request:
            return None
        
        # Check for forwarded IP first
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        # Check for real IP
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fall back to client IP
        return request.client.host if request.client else None

    def _get_user_agent(self, request: Optional[Request]) -> Optional[str]:
        """Extract user agent from request."""
        if not request:
            return None
        
        return request.headers.get("User-Agent")

    async def search_audit_logs(
        self,
        start_time: datetime,
        end_time: datetime,
        event_type: Optional[AuditEventType] = None,
        user_id: Optional[str] = None,
        limit: int = 100
    ) -> list[Dict[str, Any]]:
        """Search audit logs (for admin interface)."""
        # This is a simplified implementation
        # In production, you'd want to use a proper database or log aggregation system
        try:
            results = []
            with open(self.log_file, 'r') as f:
                for line in f:
                    try:
                        # Parse log line and filter
                        log_data = json.loads(line.split(" | ", 2)[-1])
                        log_time = datetime.fromisoformat(log_data["timestamp"])
                        
                        if start_time <= log_time <= end_time:
                            if event_type is None or log_data["event_type"] == event_type.value:
                                if user_id is None or log_data["user_id"] == user_id:
                                    results.append(log_data)
                                    if len(results) >= limit:
                                        break
                    except (json.JSONDecodeError, KeyError, ValueError):
                        continue
            
            return results
            
        except FileNotFoundError:
            logger.warning("Audit log file not found")
            return []
        except Exception as e:
            logger.error(f"Error searching audit logs: {e}")
            return []


# Global audit logger instance
audit_logger = AuditLogger()


class AuditMiddleware:
    """Middleware to automatically audit HTTP requests."""

    def __init__(self, sensitive_endpoints: list[str] = None):
        self.sensitive_endpoints = sensitive_endpoints or [
            "/admin", "/auth", "/api/v1/chat", "/api/v1/ingestion"
        ]

    async def __call__(self, request: Request, call_next):
        """Process request and audit it."""
        start_time = datetime.utcnow()
        
        # Check if this endpoint should be audited
        should_audit = any(
            request.url.path.startswith(endpoint) 
            for endpoint in self.sensitive_endpoints
        )
        
        response = await call_next(request)
        
        if should_audit:
            # Log the request/response
            await self._audit_request(request, response, start_time)
        
        return response

    async def _audit_request(self, request: Request, response: Response, start_time: datetime):
        """Audit an HTTP request."""
        try:
            # Determine event type based on endpoint and status
            if response.status_code >= 400:
                event_type = AuditEventType.ERROR_OCCURRED
                success = False
            else:
                event_type = AuditEventType.DATA_READ
                success = True
            
            # Get user info if available
            user_id = getattr(request.state, 'user_id', None)
            
            audit_logger.log_event(AuditEvent(
                timestamp=start_time,
                event_type=event_type,
                user_id=user_id,
                ip_address=audit_logger._get_client_ip(request),
                user_agent=audit_logger._get_user_agent(request),
                endpoint=str(request.url),
                method=request.method,
                details={
                    "status_code": response.status_code,
                    "duration_ms": (datetime.utcnow() - start_time).total_seconds() * 1000
                },
                success=success,
                severity="ERROR" if not success else "INFO"
            ))
            
        except Exception as e:
            logger.error(f"Failed to audit request: {e}")


# Global audit middleware instance
audit_middleware = AuditMiddleware()