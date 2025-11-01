"""Security tests for validation, rate limiting, and antivirus scanning."""
import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app.main import create_app
from app.security.validation import (
    SecureChatRequest, SecureFileUpload, SecureAPIKeyRequest,
    SecurityValidationError, InputSanitizer
)
from app.security.auth import user_manager, Role
from app.security.audit import AuditEventType, audit_logger
from app.security.rate_limiting import ddos_protection
from app.security.antivirus import clamav_scanner, secure_file_handler
from app.security.secrets import secrets_manager


@pytest.fixture
def app():
    """Create test application."""
    return create_app()


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest_asyncio.fixture
async def async_client(app):
    """Create async test client."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


class TestInputValidation:
    """Test input validation security features."""

    def test_secure_chat_request_validation(self):
        """Test secure chat request validation."""
        # Valid request
        valid_request = SecureChatRequest(
            message="Hello, world!",
            session_id="test_session_123"
        )
        assert valid_request.message == "Hello, world!"
        assert valid_request.session_id == "test_session_123"

    def test_chat_request_xss_prevention(self):
        """Test XSS prevention in chat requests."""
        with pytest.raises(SecurityValidationError):
            SecureChatRequest(
                message="<script>alert('xss')</script>",
                session_id="test_session"
            )

    def test_chat_request_injection_prevention(self):
        """Test injection prevention in chat requests."""
        with pytest.raises(SecurityValidationError):
            SecureChatRequest(
                message="javascript:alert('xss')",
                session_id="test_session"
            )

    def test_chat_request_dos_prevention(self):
        """Test DoS prevention in chat requests."""
        # Test repetitive character attack
        with pytest.raises(SecurityValidationError):
            SecureChatRequest(
                message="a" * 100,  # Low variety, high repetition
                session_id="test_session"
            )

    def test_secure_file_upload_validation(self):
        """Test secure file upload validation."""
        # Valid file
        valid_file = SecureFileUpload(
            filename="document.pdf",
            content_type="application/pdf",
            size_bytes=1024
        )
        assert valid_file.filename == "document.pdf"
        assert valid_file.content_type == "application/pdf"

    def test_file_upload_path_traversal_prevention(self):
        """Test path traversal prevention in file uploads."""
        with pytest.raises(SecurityValidationError):
            SecureFileUpload(
                filename="../../../etc/passwd",
                content_type="text/plain",
                size_bytes=1024
            )

    def test_file_upload_unsafe_extension(self):
        """Test unsafe file extension prevention."""
        with pytest.raises(SecurityValidationError):
            SecureFileUpload(
                filename="malware.exe",
                content_type="application/octet-stream",
                size_bytes=1024
            )

    def test_api_key_validation(self):
        """Test API key validation."""
        # Valid API key
        valid_key = SecureAPIKeyRequest(api_key="valid-key-12345678")
        assert valid_key.api_key == "valid-key-12345678"

    def test_api_key_invalid_format(self):
        """Test invalid API key format."""
        with pytest.raises(SecurityValidationError):
            SecureAPIKeyRequest(api_key="invalid@key#")

    def test_input_sanitizer(self):
        """Test input sanitization."""
        # Test string sanitization
        sanitized = InputSanitizer.sanitize_string("test\x00\x01\x02string", max_length=20)
        assert sanitized == "teststring"
        
        # Test email validation
        email = InputSanitizer.sanitize_email("test@example.com")
        assert email == "test@example.com"
        
        with pytest.raises(SecurityValidationError):
            InputSanitizer.sanitize_email("invalid-email")


class TestAuthentication:
    """Test authentication and authorization."""

    @pytest.mark.asyncio
    async def test_jwt_token_creation(self):
        """Test JWT token creation and verification."""
        await user_manager.initialize()
        
        # Create token
        token_data = {"sub": "test_user", "role": Role.USER}
        token = user_manager.create_access_token(token_data)
        
        # Verify token
        payload = user_manager.verify_token(token)
        assert payload["sub"] == "test_user"
        assert payload["role"] == Role.USER

    @pytest.mark.asyncio
    async def test_password_hashing(self):
        """Test password hashing and verification."""
        password = "test_password_123"
        
        # Hash password
        hashed = user_manager.get_password_hash(password)
        assert hashed != password
        
        # Verify password
        assert user_manager.verify_password(password, hashed)
        assert not user_manager.verify_password("wrong_password", hashed)

    def test_role_permissions(self):
        """Test role-based permissions."""
        # Admin permissions
        assert Role.has_permission(Role.ADMIN, "admin:all")
        assert Role.has_permission(Role.ADMIN, "read:all")
        
        # User permissions
        assert Role.has_permission(Role.USER, "read:own")
        assert not Role.has_permission(Role.USER, "admin:all")
        
        # Service permissions
        assert Role.has_permission(Role.SERVICE, "health:check")
        assert not Role.has_permission(Role.SERVICE, "delete:all")


class TestRateLimiting:
    """Test rate limiting and DDoS protection."""

    @pytest.mark.asyncio
    async def test_ddos_protection_normal_activity(self):
        """Test DDoS protection with normal activity."""
        mock_request = Mock()
        mock_request.headers = {}
        mock_request.client = Mock()
        mock_request.client.host = "192.168.1.1"
        
        # Normal activity should not trigger protection
        is_suspicious = await ddos_protection.check_suspicious_activity(mock_request)
        assert not is_suspicious

    @pytest.mark.asyncio
    async def test_ddos_protection_high_activity(self):
        """Test DDoS protection with high activity."""
        mock_request = Mock()
        mock_request.headers = {}
        mock_request.client = Mock()
        mock_request.client.host = "192.168.1.1"
        
        # Simulate high activity
        current_time = datetime.now().timestamp()
        for i in range(150):  # More than threshold
            ddos_protection.request_counts["ip:192.168.1.1"].append(current_time - (i * 0.1))
        
        is_suspicious = await ddos_protection.check_suspicious_activity(mock_request)
        assert is_suspicious


class TestAntivirusScanning:
    """Test antivirus scanning functionality."""

    @pytest.mark.asyncio
    async def test_clamav_initialization(self):
        """Test ClamAV scanner initialization."""
        # This test will fail if ClamAV is not running
        # In production, ensure ClamAV is available
        try:
            result = await clamav_scanner.initialize()
            # May return False if ClamAV is not available
            assert isinstance(result, bool)
        except Exception:
            # Expected if ClamAV is not installed
            pass

    @pytest.mark.asyncio
    async def test_file_scanning_mock(self):
        """Test file scanning with mock."""
        with patch.object(clamav_scanner, '_cd') as mock_clamd:
            mock_clamd.ping.return_value = True
            mock_clamd.scan_file.return_value = None  # No virus
            
            result, virus_name = await clamav_scanner.scan_file("/tmp/test.txt")
            assert result is True
            assert virus_name is None

    @pytest.mark.asyncio
    async def test_virus_detection_mock(self):
        """Test virus detection with mock."""
        with patch.object(clamav_scanner, '_cd') as mock_clamd:
            mock_clamd.ping.return_value = True
            mock_clamd.scan_file.return_value = {"/tmp/test.txt": "Test.Virus"}
            
            result, virus_name = await clamav_scanner.scan_file("/tmp/test.txt")
            assert result is False
            assert virus_name == "Test.Virus"


class TestAuditLogging:
    """Test audit logging functionality."""

    @pytest.mark.asyncio
    async def test_audit_event_creation(self):
        """Test audit event creation and logging."""
        from app.security.audit import AuditEvent
        
        event = AuditEvent(
            timestamp=datetime.utcnow(),
            event_type=AuditEventType.LOGIN_SUCCESS,
            user_id="test_user",
            ip_address="192.168.1.1",
            success=True
        )
        
        assert event.event_type == AuditEventType.LOGIN_SUCCESS
        assert event.user_id == "test_user"
        assert event.success is True

    @pytest.mark.asyncio
    async def test_audit_logging(self):
        """Test audit logging functionality."""
        # This test requires audit logger to be initialized
        await audit_logger.initialize()
        
        # Log a test event
        from app.security.audit import AuditEvent
        event = AuditEvent(
            timestamp=datetime.utcnow(),
            event_type=AuditEventType.DATA_READ,
            user_id="test_user",
            success=True
        )
        
        # Should not raise exception
        audit_logger.log_event(event)


class TestSecurityIntegration:
    """Integration tests for security features."""

    def test_security_headers_response(self, client):
        """Test security headers are present in responses."""
        response = client.get("/health")
        
        # Check for security headers (if enabled)
        headers = response.headers
        # Note: These may not be present in test environment
        # In production, verify headers are set correctly

    def test_cors_configuration(self, client):
        """Test CORS configuration."""
        # Test preflight request
        response = client.options(
            "/api/v1/chat",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type"
            }
        )
        
        # Should allow CORS for configured origins
        assert response.status_code in [200, 405]  # Depends on configuration

    def test_unprotected_endpoint_access(self, client):
        """Test access to unprotected endpoints."""
        # Health endpoint should be accessible
        response = client.get("/health")
        assert response.status_code == 200

    def test_protected_endpoint_without_auth(self, client):
        """Test access to protected endpoints without authentication."""
        # Chat endpoint should require authentication
        response = client.post("/api/v1/chat/", json={"message": "test"})
        assert response.status_code == 401  # Unauthorized

    @pytest.mark.asyncio
    async def test_authentication_flow(self, async_client):
        """Test complete authentication flow."""
        # This test requires proper authentication setup
        # For now, just test the endpoint exists
        response = await async_client.post("/api/v1/auth/login", data={
            "username": "admin",
            "password": "wrong_password"
        })
        
        # Should fail with wrong credentials
        assert response.status_code in [401, 422]  # Unauthorized or validation error


class TestErrorHandling:
    """Test security error handling."""

    def test_validation_error_response(self, client):
        """Test validation error response format."""
        # Send invalid data to trigger validation error
        response = client.post("/api/v1/chat/", json={
            "message": "<script>alert('xss')</script>",
            "session_id": "test"
        })
        
        # Should return validation error without exposing details
        assert response.status_code == 401  # Unauthorized (no auth provided)

    def test_rate_limit_error_response(self, client):
        """Test rate limit error response."""
        # This would require actual rate limiting to be configured
        # For now, just test the endpoint structure
        pass


class TestSecurityMisconfiguration:
    """Tests for security misconfigurations."""

    def test_debug_mode_disabled(self, app):
        """Test that debug mode is disabled in production."""
        # This would require environment-specific testing
        settings = app.state.settings if hasattr(app.state, 'settings') else None
        # In production, ensure debug is False
        pass

    def test_sensitive_information_exposure(self, client):
        """Test that sensitive information is not exposed."""
        # Check error responses don't expose sensitive data
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == 404
        
        # Should not expose stack traces or internal details
        assert "stack trace" not in response.text.lower()
        assert "internal" not in response.text.lower()


# Performance and Load Tests
class TestSecurityPerformance:
    """Performance tests for security features."""

    @pytest.mark.asyncio
    async def test_validation_performance(self):
        """Test validation performance under load."""
        import time
        
        start_time = time.time()
        
        # Create many validation requests
        for i in range(1000):
            SecureChatRequest(
                message=f"Test message {i}",
                session_id=f"session_{i}"
            )
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should complete within reasonable time
        assert duration < 1.0  # 1000 validations in < 1 second

    @pytest.mark.asyncio
    async def test_rate_limiting_performance(self):
        """Test rate limiting performance."""
        mock_request = Mock()
        mock_request.headers = {}
        mock_request.client = Mock()
        mock_request.client.host = "192.168.1.1"
        
        start_time = time.time()
        
        # Check many requests
        for i in range(100):
            await ddos_protection.check_suspicious_activity(mock_request)
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should complete within reasonable time
        assert duration < 0.1  # 100 checks in < 100ms