"""Authentication dependencies for Admin API."""

from typing import Optional
from fastapi import HTTPException, Security, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from shared.logging import get_logger

from ..core.config import settings

logger = get_logger(__name__)
security = HTTPBearer(auto_error=False)


async def verify_admin_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security)
) -> None:
    """Verify admin token for API access."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin token required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if credentials.credentials != settings.admin_token:
        logger.warning("Invalid admin token attempted", token=credentials.credentials)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    logger.debug("Admin token verified successfully")


async def verify_user_access(
    user_id: Optional[str] = None,
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security)
) -> None:
    """Verify user access based on token and user ID allowlist."""
    # First verify admin token
    await verify_admin_token(credentials)
    
    # If user_id is provided, check if it's in the allowlist
    if user_id and settings.allowed_user_ids:
        if user_id not in settings.allowed_user_ids:
            logger.warning(
                "User ID not in allowlist",
                user_id=user_id,
                allowed_ids=settings.allowed_user_ids
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User ID {user_id} is not authorized"
            )
    
    logger.debug("User access verified", user_id=user_id)


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> str:
    """Extract user ID from credentials (placeholder for future implementation)."""
    # This is a placeholder - in a real implementation, you might
    # decode a JWT token or extract user info from the token
    # For now, we'll return a default value
    return "admin"  # Default to admin user


async def require_admin(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> None:
    """Require admin authentication."""
    await verify_admin_token(credentials)


async def require_authorized_user(
    user_id: str = Depends(get_current_user_id),
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> None:
    """Require authorized user (admin or allowed user)."""
    await verify_user_access(user_id, credentials)
