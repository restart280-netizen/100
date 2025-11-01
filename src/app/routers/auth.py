"""Authentication endpoints with security features."""
from datetime import datetime, timedelta
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import get_settings
from app.security.auth import auth_manager, user_manager, Role
from app.security.audit import audit_logger, AuditEventType
from app.security.validation import SecureAPIKeyRequest, SecurityValidationError
from app.security.secrets import secrets_manager

router = APIRouter()
security = HTTPBearer()


@router.post("/login")
async def login(request: Request, username: str, password: str) -> Dict[str, Any]:
    """
    Authenticate user and return JWT token.
    Note: In production, use proper authentication flow with refresh tokens.
    """
    try:
        settings = get_settings()
        
        # Simple authentication for demo - in production, use proper user database
        if username == settings.admin_username:
            stored_hash = secrets_manager.get_admin_password_hash()
            if user_manager.verify_password(password, stored_hash):
                # Create JWT token
                token_data = {
                    "sub": username,
                    "role": Role.ADMIN,
                    "iat": datetime.utcnow()
                }
                token = user_manager.create_access_token(token_data)
                
                # Log successful login
                audit_logger.log_authentication_event(
                    event_type=AuditEventType.LOGIN_SUCCESS,
                    user_id=username,
                    request=request
                )
                
                return {
                    "access_token": token,
                    "token_type": "bearer",
                    "expires_in": settings.jwt_expiration_hours * 3600,
                    "role": Role.ADMIN
                }
        
        # Log failed login
        audit_logger.log_authentication_event(
            event_type=AuditEventType.LOGIN_FAILURE,
            user_id=username,
            success=False,
            error_message="Invalid credentials",
            request=request
        )
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        audit_logger.log_authentication_event(
            event_type=AuditEventType.LOGIN_FAILURE,
            user_id=username,
            success=False,
            error_message=str(e),
            request=request
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed"
        )


@router.post("/verify-token")
async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    request: Request = None
) -> Dict[str, Any]:
    """Verify JWT token and return user info."""
    try:
        user_info = await auth_manager.get_current_user(request, credentials)
        
        audit_logger.log_authentication_event(
            event_type=AuditEventType.TOKEN_VERIFIED,
            user_id=user_info["user_id"],
            request=request
        )
        
        return {
            "valid": True,
            "user": user_info
        }
        
    except HTTPException as e:
        audit_logger.log_authentication_event(
            event_type=AuditEventType.TOKEN_INVALID,
            success=False,
            error_message=str(e),
            request=request
        )
        raise e


@router.post("/api-key/validate")
async def validate_api_key(
    api_key_request: SecureAPIKeyRequest,
    request: Request
) -> Dict[str, Any]:
    """Validate API key for service-to-service authentication."""
    try:
        user_info = await auth_manager.authenticate_api_key(request)
        
        if user_info:
            audit_logger.log_authentication_event(
                event_type=AuditEventType.TOKEN_VERIFIED,
                user_id=user_info["user_id"],
                request=request
            )
            
            return {
                "valid": True,
                "user": user_info
            }
        else:
            audit_logger.log_authentication_event(
                event_type=AuditEventType.TOKEN_INVALID,
                success=False,
                error_message="Invalid API key",
                request=request
            )
            
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key"
            )
            
    except SecurityValidationError as e:
        audit_logger.log_authentication_event(
            event_type=AuditEventType.VALIDATION_FAILURE,
            success=False,
            error_message=str(e),
            request=request
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid API key format"
        )


@router.post("/logout")
async def logout(
    current_user: Dict[str, Any] = Depends(auth_manager.get_current_user),
    request: Request = None
) -> Dict[str, str]:
    """Logout user (token invalidation would be handled by client)."""
    audit_logger.log_authentication_event(
        event_type=AuditEventType.LOGOUT,
        user_id=current_user["user_id"],
        request=request
    )
    
    return {"message": "Logged out successfully"}