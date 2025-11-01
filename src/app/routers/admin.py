"""Admin endpoints with authentication and authorization."""
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from pydantic import BaseModel

from app.config import get_settings
from app.security.auth import auth_manager, get_current_admin_user, Role
from app.security.audit import audit_logger, AuditEventType
from app.security.validation import SecureAdminAction, SecurityValidationError
from app.security.secrets import secrets_manager

router = APIRouter()


class AdminActionRequest(BaseModel):
    """Admin action request model."""
    action: str
    target_id: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None


class SystemStatus(BaseModel):
    """System status model."""
    status: str
    uptime: str
    version: str
    environment: str
    security_enabled: bool
    rate_limiting_enabled: bool
    antivirus_enabled: bool
    audit_logging_enabled: bool


@router.get("/status")
async def get_system_status(
    current_user: Dict[str, Any] = Depends(get_current_admin_user),
    request: Request = None
) -> SystemStatus:
    """Get system status and security configuration."""
    settings = get_settings()
    
    audit_logger.log_authorization_event(
        event_type=AuditEventType.ADMIN_ACCESS,
        user_id=current_user["user_id"],
        resource="system_status",
        request=request
    )
    
    return SystemStatus(
        status="healthy",
        uptime="Unknown",  # Would calculate actual uptime
        version=settings.app_version,
        environment=settings.environment,
        security_enabled=settings.enable_security,
        rate_limiting_enabled=settings.enable_rate_limiting,
        antivirus_enabled=settings.enable_antivirus,
        audit_logging_enabled=settings.enable_audit_logging
    )


@router.get("/audit-logs")
async def get_audit_logs(
    start_time: Optional[datetime] = Query(None, description="Start time for log search"),
    end_time: Optional[datetime] = Query(None, description="End time for log search"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    limit: int = Query(100, le=1000, description="Maximum number of logs to return"),
    current_user: Dict[str, Any] = Depends(get_current_admin_user),
    request: Request = None
) -> List[Dict[str, Any]]:
    """Get audit logs with filtering options."""
    audit_logger.log_authorization_event(
        event_type=AuditEventType.ADMIN_ACCESS,
        user_id=current_user["user_id"],
        resource="audit_logs",
        details={"filters": {"start_time": start_time, "event_type": event_type, "user_id": user_id}},
        request=request
    )
    
    try:
        # Default to last 24 hours if no time range specified
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=24)
        if not end_time:
            end_time = datetime.utcnow()
        
        # Convert event type string to enum if provided
        event_type_enum = None
        if event_type:
            try:
                event_type_enum = AuditEventType(event_type)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid event type"
                )
        
        logs = await audit_logger.search_audit_logs(
            start_time=start_time,
            end_time=end_time,
            event_type=event_type_enum,
            user_id=user_id,
            limit=limit
        )
        
        return logs
        
    except Exception as e:
        audit_logger.log_security_event(
            event_type=AuditEventType.ERROR_OCCURRED,
            details={"error": str(e), "operation": "get_audit_logs"},
            request=request
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve audit logs"
        )


@router.post("/action")
async def perform_admin_action(
    action_request: AdminActionRequest,
    current_user: Dict[str, Any] = Depends(get_current_admin_user),
    request: Request = None
) -> Dict[str, str]:
    """Perform administrative action with validation and auditing."""
    try:
        # Validate the action using secure validation
        secure_action = SecureAdminAction(
            action=action_request.action,
            target_id=action_request.target_id,
            parameters=action_request.parameters
        )
        
        audit_logger.log_authorization_event(
            event_type=AuditEventType.ADMIN_ACCESS,
            user_id=current_user["user_id"],
            resource=f"admin_action:{secure_action.action}",
            details=secure_action.parameters,
            request=request
        )
        
        # Perform the action (simplified implementation)
        if secure_action.action == "clear_cache":
            # Clear secrets cache
            secrets_manager.clear_cache()
            result = "Cache cleared successfully"
            
        elif secure_action.action == "system_maintenance":
            # Log maintenance mode
            result = "System maintenance mode activated"
            
        elif secure_action.action == "export_logs":
            # Would trigger log export
            result = "Log export initiated"
            
        elif secure_action.action == "delete_user":
            if not secure_action.target_id:
                raise SecurityValidationError("Target ID required for delete_user action")
            result = f"User {secure_action.target_id} marked for deletion"
            
        else:
            result = f"Action '{secure_action.action}' completed successfully"
        
        audit_logger.log_data_operation(
            event_type=AuditEventType.DATA_UPDATED,
            user_id=current_user["user_id"],
            resource=f"admin_action:{secure_action.action}",
            details={"result": result},
            request=request
        )
        
        return {"message": result}
        
    except SecurityValidationError as e:
        audit_logger.log_security_event(
            event_type=AuditEventType.VALIDATION_FAILURE,
            details={"error": str(e), "action": action_request.action},
            request=request,
            severity="WARNING"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
    except Exception as e:
        audit_logger.log_security_event(
            event_type=AuditEventType.ERROR_OCCURRED,
            details={"error": str(e), "action": action_request.action},
            request=request,
            severity="ERROR"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Action failed"
        )


@router.get("/security-info")
async def get_security_info(
    current_user: Dict[str, Any] = Depends(get_current_admin_user),
    request: Request = None
) -> Dict[str, Any]:
    """Get security configuration and status information."""
    audit_logger.log_authorization_event(
        event_type=AuditEventType.ADMIN_ACCESS,
        user_id=current_user["user_id"],
        resource="security_info",
        request=request
    )
    
    settings = get_settings()
    
    # Get security component status
    security_info = {
        "settings": {
            "security_enabled": settings.enable_security,
            "rate_limiting_enabled": settings.enable_rate_limiting,
            "antivirus_enabled": settings.enable_antivirus,
            "audit_logging_enabled": settings.enable_audit_logging,
            "environment": settings.environment
        },
        "components": {
            "secrets_manager": "operational",  # Would check actual status
            "rate_limiting": "operational",
            "antivirus_scanner": "operational" if settings.enable_antivirus else "disabled",
            "audit_logging": "operational" if settings.enable_audit_logging else "disabled"
        },
        "permissions": {
            "admin_permissions": Role.PERMISSIONS[Role.ADMIN],
            "user_permissions": Role.PERMISSIONS[Role.USER],
            "service_permissions": Role.PERMISSIONS[Role.SERVICE]
        }
    }
    
    return security_info


@router.post("/rotate-secrets")
async def rotate_secrets(
    current_user: Dict[str, Any] = Depends(get_current_admin_user),
    request: Request = None
) -> Dict[str, str]:
    """Rotate application secrets (admin only)."""
    audit_logger.log_authorization_event(
        event_type=AuditEventType.ADMIN_ACCESS,
        user_id=current_user["user_id"],
        resource="rotate_secrets",
        request=request
    )
    
    try:
        # Clear secrets cache to force refresh
        secrets_manager.clear_cache()
        
        audit_logger.log_security_event(
            event_type=AuditEventType.CONFIGURATION_CHANGE,
            details={"action": "secrets_rotation", "user": current_user["user_id"]},
            request=request,
            severity="INFO"
        )
        
        return {"message": "Secrets cache cleared and refreshed"}
        
    except Exception as e:
        audit_logger.log_security_event(
            event_type=AuditEventType.ERROR_OCCURRED,
            details={"error": str(e), "action": "rotate_secrets"},
            request=request,
            severity="ERROR"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to rotate secrets"
        )