# FastAPI Service - Security Implementation

A secure FastAPI service with comprehensive security features including authentication, input validation, rate limiting, antivirus scanning, and audit logging.

## 🔐 Security Features

### Authentication & Authorization
- **JWT-based Authentication**: Secure token-based authentication with configurable expiration
- **Role-Based Access Control (RBAC)**: Admin, User, and Service roles with granular permissions
- **API Key Authentication**: Service-to-service authentication support
- **Password Security**: bcrypt hashing with salt for secure password storage
- **Multi-Factor Authentication Ready**: Infrastructure prepared for MFA implementation

### Input Validation & Sanitization
- **XSS Prevention**: Comprehensive cross-site scripting attack prevention
- **SQL Injection Protection**: Parameterized queries and input validation
- **Path Traversal Prevention**: File upload path validation and sanitization
- **Content Type Validation**: Whitelist-based file type validation
- **Input Sanitization**: Automatic sanitization of user inputs
- **DoS Prevention**: Protection against repetitive character attacks

### Rate Limiting & DDoS Protection
- **Redis-based Rate Limiting**: Distributed rate limiting with Redis backend
- **Multiple Rate Tiers**: Per-minute and per-hour rate limits
- **Anomaly Detection**: Suspicious activity pattern recognition
- **Automatic Blocking**: Temporary IP blocking for violations
- **User-specific Limits**: Different limits for authenticated vs anonymous users

### Antivirus & File Security
- **ClamAV Integration**: Real-time antivirus scanning for file uploads
- **File Type Validation**: Whitelist of allowed file extensions and MIME types
- **Size Limits**: Configurable maximum file size restrictions
- **Secure File Storage**: Isolated upload directory with secure naming
- **Virus Detection**: Immediate blocking of malicious files

### Audit Logging & Monitoring
- **Comprehensive Audit Trail**: All security-relevant events logged
- **Structured Logging**: JSON format for easy analysis and monitoring
- **Event Classification**: Different event types for security, authentication, and data operations
- **Log Retention**: Configurable log rotation and retention policies
- **Real-time Monitoring**: Alerting capabilities for security events

### Secrets Management
- **AWS Secrets Manager Integration**: Centralized secrets management
- **Environment Variable Fallback**: Local development support with dotenv
- **Secret Caching**: In-memory caching with cache invalidation
- **Secret Rotation**: Support for automated secret rotation
- **Secure Storage**: Encrypted storage of sensitive configuration

### Security Headers & CORS
- **OWASP Security Headers**: Complete set of security HTTP headers
- **CORS Configuration**: Configurable Cross-Origin Resource Sharing
- **Content Security Policy**: CSP header for XSS protection
- **HSTS Support**: HTTP Strict Transport Security
- **XSS Protection**: Browser XSS protection headers

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+ (for local development)
- Redis (for rate limiting)
- ClamAV (for antivirus scanning)

### Using Docker Compose (Recommended)

1. **Clone and Setup**
   ```bash
   git clone <repository-url>
   cd fastapi-service
   cp .env.example .env
   ```

2. **Configure Environment**
   Edit `.env` file with your configuration:
   ```bash
   # Security Configuration
   ENABLE_SECURITY=true
   ENABLE_RATE_LIMITING=true
   ENABLE_ANTIVIRUS=true
   ENABLE_AUDIT_LOGGING=true
   
   # Secrets (use AWS Secrets Manager in production)
   JWT_SECRET_KEY=your-super-secret-jwt-key
   API_KEYS=key1,key2,key3
   ADMIN_PASSWORD_HASH=$2b$12$your.hash.here
   ```

3. **Start Services**
   ```bash
   docker-compose up -d
   ```

4. **Verify Security Features**
   ```bash
   # Run security tests
   python scripts/security_test.py
   
   # Check service health
   curl http://localhost:8000/health
   ```

### Local Development

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```

2. **Setup Environment**
   ```bash
   export ENABLE_SECURITY=true
   export JWT_SECRET_KEY=your-secret-key
   export REDIS_URL=redis://localhost:6379
   ```

3. **Start Services**
   ```bash
   # Start Redis
   redis-server
   
   # Start ClamAV (optional)
   clamd &
   
   # Start FastAPI service
   uvicorn src.app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## 📋 API Documentation

### Authentication Endpoints

#### Login
```http
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded

username=admin&password=your-password
```

#### Verify Token
```http
POST /api/v1/auth/verify-token
Authorization: Bearer <jwt-token>
```

#### Validate API Key
```http
POST /api/v1/auth/api-key/validate
Content-Type: application/json
X-API-Key: <api-key>

{
  "api_key": "your-api-key"
}
```

### Protected Endpoints

#### Chat API
```http
POST /api/v1/chat/
Authorization: Bearer <jwt-token>
Content-Type: application/json

{
  "message": "Hello, world!",
  "session_id": "optional-session-id"
}
```

#### File Upload
```http
POST /api/v1/ingestion/file
Authorization: Bearer <jwt-token>
Content-Type: multipart/form-data

file: <file>
source: upload-source
```

### Admin Endpoints

#### System Status
```http
GET /admin/status
Authorization: Bearer <admin-jwt-token>
```

#### Audit Logs
```http
GET /admin/audit-logs?start_time=2024-01-01T00:00:00Z&limit=100
Authorization: Bearer <admin-jwt-token>
```

## 🔧 Configuration

### Security Settings

| Setting | Default | Description |
|----------|---------|-------------|
| `ENABLE_SECURITY` | `true` | Enable/disable all security features |
| `ENABLE_RATE_LIMITING` | `true` | Enable rate limiting |
| `ENABLE_ANTIVIRUS` | `true` | Enable antivirus scanning |
| `ENABLE_AUDIT_LOGGING` | `true` | Enable audit logging |
| `ENABLE_SECURITY_HEADERS` | `true` | Enable security HTTP headers |

### Rate Limiting Configuration

| Setting | Default | Description |
|----------|---------|-------------|
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | `100` | Requests per minute per user |
| `RATE_LIMIT_REQUESTS_PER_HOUR` | `1000` | Requests per hour per user |

### File Upload Configuration

| Setting | Default | Description |
|----------|---------|-------------|
| `MAX_FILE_SIZE` | `104857600` | Maximum file size (100MB) |
| `UPLOAD_DIRECTORY` | `uploads` | Upload directory path |

## 🧪 Testing

### Security Tests

Run comprehensive security tests:

```bash
# Run all security tests
python scripts/security_test.py

# Run specific test category
python scripts/security_test.py --category validation
python scripts/security_test.py --category authentication
python scripts/security_test.py --category rate_limiting
```

### Unit Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/app --cov-report=html

# Run security tests only
pytest tests/test_security.py -v
```

### Load Testing

```bash
# Install load testing tools
pip install locust

# Run load tests
locust -f tests/load_test.py --host=http://localhost:8000
```

## 🛡️ Security Best Practices

### Production Deployment

1. **Environment Configuration**
   ```bash
   ENVIRONMENT=production
   DEBUG=false
   ENABLE_SECURITY=true
   ```

2. **Secrets Management**
   - Use AWS Secrets Manager for production secrets
   - Rotate secrets regularly
   - Use strong, unique passwords and keys

3. **Network Security**
   - Use HTTPS/TLS for all communications
   - Configure proper firewall rules
   - Use VPN for admin access

4. **Monitoring & Alerting**
   - Set up log aggregation (ELK stack, Splunk)
   - Configure security alerts
   - Monitor rate limiting violations

### Security Headers

The application automatically includes these security headers:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Strict-Transport-Security: max-age=31536000`
- `Content-Security-Policy: default-src 'self'`
- `Referrer-Policy: strict-origin-when-cross-origin`

### Input Validation

All user inputs are validated using:
- Pydantic models for type validation
- Custom security validators
- XSS and injection pattern detection
- Length and format restrictions

### Authentication Security

- JWT tokens with RS256 signing
- Configurable token expiration
- Secure password hashing with bcrypt
- Role-based access control

## 📊 Monitoring & Auditing

### Audit Events

The system logs these security events:
- Authentication successes/failures
- Authorization decisions
- Data operations (create, read, update, delete)
- File operations (upload, download, scan results)
- Security violations and suspicious activity
- System events (startup, shutdown, configuration changes)

### Security Metrics

Monitor these key metrics:
- Authentication failure rate
- Rate limiting violations
- Virus detection rate
- Suspicious activity alerts
- API response times
- Error rates by endpoint

### Log Analysis

Audit logs are structured in JSON format:
```json
{
  "timestamp": "2024-01-01T12:00:00.000Z",
  "event_type": "login_success",
  "user_id": "admin",
  "ip_address": "192.168.1.1",
  "user_agent": "Mozilla/5.0...",
  "endpoint": "/api/v1/auth/login",
  "method": "POST",
  "success": true,
  "severity": "INFO"
}
```

## 🔄 Maintenance

### Regular Tasks

1. **Security Updates**
   ```bash
   # Update dependencies
   pip install --upgrade -r requirements.txt
   
   # Update ClamAV signatures
   freshclam
   ```

2. **Secrets Rotation**
   ```bash
   # Rotate JWT secret
   python scripts/rotate_secrets.py
   ```

3. **Log Management**
   ```bash
   # Rotate audit logs
   logrotate /etc/logrotate.d/fastapi-service
   ```

4. **Security Audits**
   - Run security tests weekly
   - Review audit logs monthly
   - Perform penetration testing quarterly

### Backup & Recovery

1. **Database Backups**
   ```bash
   # Regular database backups
   pg_dump dbname > backup.sql
   ```

2. **Configuration Backups**
   ```bash
   # Backup configuration and secrets
   tar -czf config-backup.tar.gz .env config/
   ```

3. **Log Backups**
   ```bash
   # Archive old audit logs
   tar -czf audit-logs-2024-01.tar.gz logs/audit-2024-01*
   ```

## 🚨 Incident Response

### Security Incident Procedure

1. **Detection**
   - Monitor security alerts
   - Review audit logs
   - Check system metrics

2. **Containment**
   - Block malicious IPs
   - Disable compromised accounts
   - Isolate affected systems

3. **Investigation**
   - Analyze logs and evidence
   - Determine root cause
   - Assess impact

4. **Recovery**
   - Patch vulnerabilities
   - Restore from backups
   - Monitor for recurrence

### Emergency Contacts

- Security Team: security@company.com
- Incident Response: incident@company.com
- System Administrator: admin@company.com

## 📚 Additional Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [FastAPI Security Documentation](https://fastapi.tiangolo.com/tutorial/security/)
- [JWT Best Practices](https://auth0.com/blog/json-web-token-best-practices)
- [Security Headers Reference](https://securityheaders.com/)

## 🤝 Contributing

When contributing to security features:

1. Follow security coding standards
2. Add comprehensive tests
3. Update documentation
4. Perform security review
5. Test in staging environment

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

**Security Team**: security@company.com  
**Last Updated**: 2024-01-01  
**Version**: 1.0.0