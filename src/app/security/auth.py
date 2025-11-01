"""Authentication and authorization system for API endpoints."""
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from loguru import logger

from app.security.secrets import secrets_manager


class AuthError(Exception):
    """Custom authentication error."""
    pass


class UserManager:
    """User management and authentication."""

    def __init__(self):
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.jwt_secret_key = None
        self.jwt_algorithm = "HS256"
        self.jwt_expiration = timedelta(hours=24)

    async def initialize(self):
        """Initialize authentication system."""
        self.jwt_secret_key = secrets_manager.get_jwt_secret_key()
        logger.info("User manager initialized")

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        try:
            return self.pwd_context.verify(plain_password, hashed_password)
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False

    def get_password_hash(self, password: str) -> str:
        """Hash a password."""
        try:
            return self.pwd_context.hash(password)
        except Exception as e:
            logger.error(f"Password hashing error: {e}")
            raise AuthError("Password hashing failed")

    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token."""
        if not self.jwt_secret_key:
            raise AuthError("Authentication system not initialized")

        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + self.jwt_expiration
        
        to_encode.update({"exp": expire})
        
        try:
            encoded_jwt = jwt.encode(to_encode, self.jwt_secret_key, algorithm=self.jwt_algorithm)
            return encoded_jwt
        except Exception as e:
            logger.error(f"JWT token creation error: {e}")
            raise AuthError("Token creation failed")

    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode JWT token."""
        if not self.jwt_secret_key:
            raise AuthError("Authentication system not initialized")

        try:
            payload = jwt.decode(token, self.jwt_secret_key, algorithms=[self.jwt_algorithm])
            return payload
        except JWTError as e:
            logger.warning(f"JWT token verification failed: {e}")
            raise AuthError("Invalid token")

    def generate_api_key(self) -> str:
        """Generate a secure API key."""
        return secrets.token_urlsafe(32)

    def hash_api_key(self, api_key: str) -> str:
        """Hash an API key for storage."""
        return hashlib.sha256(api_key.encode()).hexdigest()

    def verify_api_key(self, api_key: str, hashed_key: str) -> bool:
        """Verify an API key against its hash."""
        return self.hash_api_key(api_key) == hashed_key


# Global user manager instance
user_manager = UserManager()


class Role:
    """User roles and permissions."""
    
    ADMIN = "admin"
    USER = "user"
    SERVICE = "service"
    
    PERMISSIONS = {
        ADMIN: [
            "read:all", "write:all", "delete:all", "admin:all",
            "access:logs", "access:metrics", "access:users", "system:maintenance"
        ],
        USER: [
            "read:own", "write:own", "chat:access", "upload:files"
        ],
        SERVICE: [
            "health:check", "metrics:access", "service:internal"
        ]
    }

    @classmethod
    def has_permission(cls, role: str, permission: str) -> bool:
        """Check if a role has a specific permission."""
        return permission in cls.PERMISSIONS.get(role, [])


class SecurityHeaders:
    """Security headers middleware."""

    @staticmethod
    def get_security_headers() -> Dict[str, str]:
        """Get security headers for HTTP responses."""
        return {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
        }


# HTTP Bearer authentication scheme
security = HTTPBearer(auto_error=False)


class AuthenticationManager:
    """Main authentication and authorization manager."""

    def __init__(self):
        self.user_manager = user_manager

    async def get_current_user(
        self, 
        request: Request,
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
    ) -> Dict[str, Any]:
        """Get current authenticated user from JWT token."""
        if credentials is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"},
            )

        try:
            payload = self.user_manager.verify_token(credentials.credentials)
            user_id: str = payload.get("sub")
            role: str = payload.get("role", "user")
            
            if user_id is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token payload",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            return {
                "user_id": user_id,
                "role": role,
                "permissions": Role.PERMISSIONS.get(role, [])
            }
            
        except AuthError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

    async def get_current_admin_user(
        self,
        current_user: Dict[str, Any] = Depends(get_current_user)
    ) -> Dict[str, Any]:
        """Get current authenticated admin user."""
        if current_user["role"] != Role.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        return current_user

    async def authenticate_api_key(self, request: Request) -> Optional[Dict[str, Any]]:
        """Authenticate using API key."""
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            return None
        
        try:
            valid_keys = secrets_manager.get_api_keys()
            if api_key in valid_keys:
                return {
                    "user_id": f"api_key_{api_key[:8]}",
                    "role": Role.SERVICE,
                    "permissions": Role.PERMISSIONS[Role.SERVICE]
                }
        except Exception as e:
            logger.error(f"API key authentication error: {e}")
        
        return None

    async def require_permission(self, permission: str):
        """Decorator to require specific permission."""
        def permission_checker(current_user: Dict[str, Any] = Depends(get_current_user)):
            if permission not in current_user["permissions"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission '{permission}' required"
                )
            return current_user
        
        return permission_checker

    async def basic_auth(self, request: Request) -> Optional[Dict[str, Any]]:
        """Basic authentication for admin endpoints."""
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Basic "):
            return None
        
        try:
            import base64
            credentials = base64.b64decode(auth_header[6:]).decode("utf-8")
            username, password = credentials.split(":", 1)
            
            # For admin access, check against stored credentials
            if username == "admin":
                stored_hash = secrets_manager.get_admin_password_hash()
                if user_manager.verify_password(password, stored_hash):
                    return {
                        "user_id": "admin",
                        "role": Role.ADMIN,
                        "permissions": Role.PERMISSIONS[Role.ADMIN]
                    }
        except Exception as e:
            logger.warning(f"Basic authentication error: {e}")
        
        return None


# Global authentication manager
auth_manager = AuthenticationManager()


# Dependency functions for FastAPI
get_current_user = auth_manager.get_current_user
get_current_admin_user = auth_manager.get_current_admin_user
require_permission = auth_manager.require_permission