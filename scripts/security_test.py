#!/usr/bin/env python3
"""
Security validation script for FastAPI service.
Tests all implemented security features and provides a comprehensive security report.
"""

import asyncio
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

import httpx
import pytest
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from app.security.validation import (
    SecureChatRequest, SecureFileUpload, SecureAPIKeyRequest,
    SecurityValidationError, InputSanitizer
)
from app.security.auth import user_manager, Role
from app.security.audit import AuditEventType, audit_logger
from app.security.rate_limiting import ddos_protection
from app.security.antivirus import clamav_scanner, secure_file_handler
from app.security.secrets import secrets_manager


class SecurityTester:
    """Comprehensive security testing suite."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.console = Console()
        self.results = {
            "validation_tests": [],
            "authentication_tests": [],
            "rate_limiting_tests": [],
            "antivirus_tests": [],
            "api_tests": [],
            "audit_tests": []
        }
        self.passed = 0
        self.failed = 0
        self.warnings = 0

    def log_test(self, category: str, test_name: str, passed: bool, 
                 details: str = "", severity: str = "info"):
        """Log test result."""
        result = {
            "test": test_name,
            "passed": passed,
            "details": details,
            "severity": severity,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.results[category].append(result)
        
        if passed:
            self.passed += 1
            status = "✅ [green]PASSED[/green]"
        else:
            self.failed += 1
            status = "❌ [red]FAILED[/red]"
        
        self.console.print(f"{status} {test_name}: {details}")

    async def run_validation_tests(self):
        """Test input validation security features."""
        self.console.print("\n[bold blue]Testing Input Validation[/bold blue]")
        
        # Test XSS prevention
        try:
            with pytest.raises(SecurityValidationError):
                SecureChatRequest(
                    message="<script>alert('xss')</script>",
                    session_id="test"
                )
            self.log_test("validation_tests", "XSS Prevention", True, 
                          "Blocked script tags in chat messages")
        except AssertionError:
            self.log_test("validation_tests", "XSS Prevention", False,
                          "Failed to block script tags")

        # Test SQL injection prevention
        try:
            with pytest.raises(SecurityValidationError):
                SecureChatRequest(
                    message="'; DROP TABLE users; --",
                    session_id="test"
                )
            self.log_test("validation_tests", "SQL Injection Prevention", True,
                          "Blocked SQL injection patterns")
        except AssertionError:
            self.log_test("validation_tests", "SQL Injection Prevention", False,
                          "Failed to block SQL injection patterns")

        # Test path traversal prevention
        try:
            with pytest.raises(SecurityValidationError):
                SecureFileUpload(
                    filename="../../../etc/passwd",
                    content_type="text/plain",
                    size_bytes=1024
                )
            self.log_test("validation_tests", "Path Traversal Prevention", True,
                          "Blocked path traversal in filenames")
        except AssertionError:
            self.log_test("validation_tests", "Path Traversal Prevention", False,
                          "Failed to block path traversal")

        # Test file extension validation
        try:
            with pytest.raises(SecurityValidationError):
                SecureFileUpload(
                    filename="malware.exe",
                    content_type="application/octet-stream",
                    size_bytes=1024
                )
            self.log_test("validation_tests", "File Extension Validation", True,
                          "Blocked dangerous file extensions")
        except AssertionError:
            self.log_test("validation_tests", "File Extension Validation", False,
                          "Failed to block dangerous file extensions")

        # Test input sanitization
        try:
            sanitized = InputSanitizer.sanitize_string("test\x00\x01\x02string")
            assert sanitized == "teststring"
            self.log_test("validation_tests", "Input Sanitization", True,
                          "Successfully sanitized control characters")
        except AssertionError:
            self.log_test("validation_tests", "Input Sanitization", False,
                          "Failed to sanitize input properly")

    async def run_authentication_tests(self):
        """Test authentication and authorization."""
        self.console.print("\n[bold blue]Testing Authentication[/bold blue]")
        
        try:
            await user_manager.initialize()
            
            # Test JWT token creation and verification
            token_data = {"sub": "test_user", "role": Role.USER}
            token = user_manager.create_access_token(token_data)
            payload = user_manager.verify_token(token)
            
            assert payload["sub"] == "test_user"
            assert payload["role"] == Role.USER
            self.log_test("authentication_tests", "JWT Token Creation/Verification", True,
                          "JWT tokens created and verified successfully")
        except Exception as e:
            self.log_test("authentication_tests", "JWT Token Creation/Verification", False,
                          f"JWT token test failed: {str(e)}")

        # Test password hashing
        try:
            password = "test_password_123"
            hashed = user_manager.get_password_hash(password)
            assert hashed != password
            assert user_manager.verify_password(password, hashed)
            assert not user_manager.verify_password("wrong_password", hashed)
            self.log_test("authentication_tests", "Password Hashing", True,
                          "Password hashing and verification working")
        except Exception as e:
            self.log_test("authentication_tests", "Password Hashing", False,
                          f"Password hashing test failed: {str(e)}")

        # Test role permissions
        try:
            assert Role.has_permission(Role.ADMIN, "admin:all")
            assert not Role.has_permission(Role.USER, "admin:all")
            assert Role.has_permission(Role.SERVICE, "health:check")
            self.log_test("authentication_tests", "Role-Based Permissions", True,
                          "Role-based access control working correctly")
        except AssertionError:
            self.log_test("authentication_tests", "Role-Based Permissions", False,
                          "Role-based access control not working correctly")

    async def run_rate_limiting_tests(self):
        """Test rate limiting and DDoS protection."""
        self.console.print("\n[bold blue]Testing Rate Limiting[/bold blue]")
        
        # Mock request for testing
        class MockRequest:
            def __init__(self, ip: str):
                self.headers = {}
                self.client = type('Client', (), {'host': ip})()

        # Test normal activity
        try:
            mock_request = MockRequest("192.168.1.1")
            is_suspicious = await ddos_protection.check_suspicious_activity(mock_request)
            assert not is_suspicious
            self.log_test("rate_limiting_tests", "Normal Activity Detection", True,
                          "Normal activity not flagged as suspicious")
        except Exception as e:
            self.log_test("rate_limiting_tests", "Normal Activity Detection", False,
                          f"Normal activity test failed: {str(e)}")

        # Test high activity simulation
        try:
            mock_request = MockRequest("192.168.1.2")
            current_time = time.time()
            
            # Simulate high activity
            for i in range(150):  # Above threshold
                ddos_protection.request_counts["ip:192.168.1.2"].append(current_time - (i * 0.1))
            
            is_suspicious = await ddos_protection.check_suspicious_activity(mock_request)
            assert is_suspicious
            self.log_test("rate_limiting_tests", "High Activity Detection", True,
                          "High activity correctly flagged as suspicious")
        except Exception as e:
            self.log_test("rate_limiting_tests", "High Activity Detection", False,
                          f"High activity test failed: {str(e)}")

    async def run_antivirus_tests(self):
        """Test antivirus scanning functionality."""
        self.console.print("\n[bold blue]Testing Antivirus Scanning[/bold blue]")
        
        try:
            # Test ClamAV initialization
            result = await clamav_scanner.initialize()
            self.log_test("antivirus_tests", "ClamAV Initialization", True,
                          f"ClamAV initialization completed: {result}")
        except Exception as e:
            self.log_test("antivirus_tests", "ClamAV Initialization", False,
                          f"ClamAV initialization failed: {str(e)}", "warning")
            self.warnings += 1

        # Test file scanning (mock)
        try:
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
                f.write("This is a test file for antivirus scanning")
                temp_file = f.name
            
            # This will fail if ClamAV is not running, which is expected in testing
            try:
                result, virus_name = await clamav_scanner.scan_file(temp_file)
                self.log_test("antivirus_tests", "File Scanning", True,
                              f"File scanned successfully: {result}")
            except Exception as scan_error:
                self.log_test("antivirus_tests", "File Scanning", False,
                              f"File scanning failed (ClamAV may not be running): {str(scan_error)}", "warning")
                self.warnings += 1
            
            os.unlink(temp_file)
        except Exception as e:
            self.log_test("antivirus_tests", "File Scanning", False,
                          f"File scanning setup failed: {str(e)}")

    async def run_api_tests(self):
        """Test API security features."""
        self.console.print("\n[bold blue]Testing API Security[/bold blue]")
        
        async with httpx.AsyncClient(base_url=self.base_url, timeout=10.0) as client:
            # Test health endpoint (should be accessible)
            try:
                response = await client.get("/health")
                assert response.status_code == 200
                self.log_test("api_tests", "Health Endpoint Access", True,
                              "Health endpoint accessible")
            except Exception as e:
                self.log_test("api_tests", "Health Endpoint Access", False,
                              f"Health endpoint test failed: {str(e)}")

            # Test protected endpoint without authentication
            try:
                response = await client.post("/api/v1/chat/", json={"message": "test"})
                assert response.status_code == 401
                self.log_test("api_tests", "Protected Endpoint Authentication", True,
                              "Protected endpoint correctly requires authentication")
            except Exception as e:
                self.log_test("api_tests", "Protected Endpoint Authentication", False,
                              f"Authentication test failed: {str(e)}")

            # Test security headers
            try:
                response = await client.get("/health")
                headers = response.headers
                
                security_headers = [
                    "x-content-type-options",
                    "x-frame-options",
                    "x-xss-protection"
                ]
                
                missing_headers = []
                for header in security_headers:
                    if header not in headers:
                        missing_headers.append(header)
                
                if not missing_headers:
                    self.log_test("api_tests", "Security Headers", True,
                                  "All security headers present")
                else:
                    self.log_test("api_tests", "Security Headers", False,
                                  f"Missing security headers: {missing_headers}", "warning")
                    self.warnings += 1
            except Exception as e:
                self.log_test("api_tests", "Security Headers", False,
                              f"Security headers test failed: {str(e)}")

    async def run_audit_tests(self):
        """Test audit logging functionality."""
        self.console.print("\n[bold blue]Testing Audit Logging[/bold blue]")
        
        try:
            await audit_logger.initialize()
            
            from app.security.audit import AuditEvent
            event = AuditEvent(
                timestamp=datetime.utcnow(),
                event_type=AuditEventType.LOGIN_SUCCESS,
                user_id="test_user",
                success=True
            )
            
            audit_logger.log_event(event)
            self.log_test("audit_tests", "Audit Event Logging", True,
                          "Audit events logged successfully")
        except Exception as e:
            self.log_test("audit_tests", "Audit Event Logging", False,
                          f"Audit logging test failed: {str(e)}")

    async def run_secrets_tests(self):
        """Test secrets management."""
        self.console.print("\n[bold blue]Testing Secrets Management[/bold blue]")
        
        try:
            # Test secret retrieval
            jwt_secret = secrets_manager.get_jwt_secret_key()
            assert jwt_secret is not None
            self.log_test("validation_tests", "Secrets Management", True,
                          "Secrets retrieval working correctly")
        except Exception as e:
            self.log_test("validation_tests", "Secrets Management", False,
                          f"Secrets management test failed: {str(e)}")

    def generate_report(self):
        """Generate comprehensive security report."""
        self.console.print("\n[bold green]Security Test Report[/bold green]")
        
        # Summary table
        table = Table(title="Test Summary")
        table.add_column("Category", style="cyan")
        table.add_column("Passed", style="green")
        table.add_column("Failed", style="red")
        table.add_column("Warnings", style="yellow")
        table.add_column("Total", style="blue")
        
        for category, tests in self.results.items():
            passed = sum(1 for t in tests if t["passed"])
            failed = sum(1 for t in tests if not t["passed"])
            warnings = sum(1 for t in tests if t.get("severity") == "warning")
            total = len(tests)
            
            table.add_row(category.replace("_tests", "").title(), str(passed), 
                         str(failed), str(warnings), str(total))
        
        table.add_row("TOTAL", str(self.passed), str(self.failed), 
                      str(self.warnings), str(self.passed + self.failed))
        
        self.console.print(table)
        
        # Security score
        total_tests = self.passed + self.failed
        if total_tests > 0:
            score = (self.passed / total_tests) * 100
            score_color = "green" if score >= 80 else "yellow" if score >= 60 else "red"
            self.console.print(f"\n[bold]Security Score: [{score_color}]{score:.1f}%[/{score_color}][/bold]")
        
        # Failed tests details
        if self.failed > 0:
            self.console.print("\n[bold red]Failed Tests Details:[/bold red]")
            for category, tests in self.results.items():
                failed_tests = [t for t in tests if not t["passed"]]
                if failed_tests:
                    self.console.print(f"\n{category.replace('_', ' ').title()}:")
                    for test in failed_tests:
                        self.console.print(f"  ❌ {test['test']}: {test['details']}")
        
        # Recommendations
        self.console.print("\n[bold blue]Security Recommendations:[/bold blue]")
        recommendations = [
            "Enable HTTPS in production environments",
            "Use AWS Secrets Manager for production secrets",
            "Configure proper CORS origins for production",
            "Enable Multi-Factor Authentication (MFA)",
            "Set up security monitoring and alerting",
            "Regular security audits and penetration testing",
            "Keep dependencies updated",
            "Implement backup and disaster recovery procedures"
        ]
        
        for rec in recommendations:
            self.console.print(f"  • {rec}")
        
        # Save detailed report
        report_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "summary": {
                "total_tests": total_tests,
                "passed": self.passed,
                "failed": self.failed,
                "warnings": self.warnings,
                "score": score if total_tests > 0 else 0
            },
            "results": self.results,
            "recommendations": recommendations
        }
        
        with open("security_report.json", "w") as f:
            json.dump(report_data, f, indent=2)
        
        self.console.print(f"\n📄 Detailed report saved to: [cyan]security_report.json[/cyan]")

    async def run_all_tests(self):
        """Run all security tests."""
        self.console.print(Panel.fit(
            "[bold red]FastAPI Security Testing Suite[/bold red]\n"
            "Comprehensive security validation for implemented features",
            border_style="red"
        ))
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            tasks = {
                "validation": progress.add_task("Testing Input Validation...", total=None),
                "authentication": progress.add_task("Testing Authentication...", total=None),
                "rate_limiting": progress.add_task("Testing Rate Limiting...", total=None),
                "antivirus": progress.add_task("Testing Antivirus...", total=None),
                "api": progress.add_task("Testing API Security...", total=None),
                "audit": progress.add_task("Testing Audit Logging...", total=None),
                "secrets": progress.add_task("Testing Secrets Management...", total=None)
            }
            
            await self.run_validation_tests()
            progress.update(tasks["validation"], completed=True)
            
            await self.run_authentication_tests()
            progress.update(tasks["authentication"], completed=True)
            
            await self.run_rate_limiting_tests()
            progress.update(tasks["rate_limiting"], completed=True)
            
            await self.run_antivirus_tests()
            progress.update(tasks["antivirus"], completed=True)
            
            await self.run_api_tests()
            progress.update(tasks["api"], completed=True)
            
            await self.run_audit_tests()
            progress.update(tasks["audit"], completed=True)
            
            await self.run_secrets_tests()
            progress.update(tasks["secrets"], completed=True)
        
        self.generate_report()


async def main():
    """Main function to run security tests."""
    import argparse
    
    parser = argparse.ArgumentParser(description="FastAPI Security Testing Suite")
    parser.add_argument("--url", default="http://localhost:8000", 
                       help="Base URL for API testing")
    parser.add_argument("--category", choices=[
        "validation", "authentication", "rate_limiting", 
        "antivirus", "api", "audit", "secrets"
    ], help="Run specific test category")
    
    args = parser.parse_args()
    
    tester = SecurityTester(args.url)
    
    if args.category:
        # Run specific category
        test_methods = {
            "validation": tester.run_validation_tests,
            "authentication": tester.run_authentication_tests,
            "rate_limiting": tester.run_rate_limiting_tests,
            "antivirus": tester.run_antivirus_tests,
            "api": tester.run_api_tests,
            "audit": tester.run_audit_tests,
            "secrets": tester.run_secrets_tests
        }
        
        if args.category in test_methods:
            await test_methods[args.category]()
            tester.generate_report()
    else:
        # Run all tests
        await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())