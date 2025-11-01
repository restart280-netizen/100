# Deployment Scripts

This repository contains comprehensive deployment scripts and configurations for containerized applications.

## Quick Start

### Local Development
```bash
# Copy environment configuration
cp .env.example .env

# Start development environment
docker-compose up -d

# View logs
docker-compose logs -f app
```

### Production Deployment
```bash
# Build and push container image
./scripts/build-and-push.sh v1.0.0 your-registry.com/company

# Deploy to production (blue-green)
./scripts/blue-green-deploy.sh production v1.0.0

# Validate deployment
./scripts/validate-deployment.sh production
```

## Directory Structure

```
├── scripts/                 # Deployment and management scripts
│   ├── build-and-push.sh    # Build and push container images
│   ├── blue-green-deploy.sh # Blue-green deployment automation
│   ├── rollback.sh          # Rollback procedures
│   └── validate-deployment.sh # Deployment validation
├── k8s/                     # Kubernetes manifests
│   ├── deployment.yaml      # Application deployment
│   ├── service.yaml         # Service configuration
│   ├── ingress.yaml         # Ingress configuration
│   ├── configmap.yaml       # Application configuration
│   ├── secret.yaml          # Sensitive configuration
│   └── hpa.yaml            # Horizontal pod autoscaling
├── helm/                    # Helm chart
│   ├── Chart.yaml          # Chart metadata
│   ├── values.yaml         # Default values
│   └── templates/          # Kubernetes templates
├── docker-compose.yml       # Production Docker Compose
├── docker-compose.override.yml # Development override
├── docker-compose.staging.yml # Staging profile
├── nginx/                   # Nginx configuration
├── monitoring/              # Monitoring configuration
└── docs/                    # Documentation
    ├── DEPLOYMENT.md        # Detailed deployment guide
    └── OPERATIONS.md        # Operations runbook
```

## Features

- **Blue-Green Deployment**: Zero-downtime deployments with automatic rollback
- **Multi-Environment Support**: Development, staging, and production configurations
- **Container Registry Integration**: Automated image building and pushing
- **Health Checks**: Comprehensive deployment validation
- **Rollback Capabilities**: Quick rollback to previous versions
- **Monitoring**: Prometheus metrics and Grafana dashboards
- **Security**: SSL/TLS, secrets management, and security scanning
- **Scaling**: Horizontal pod autoscaling and resource management
- **CI/CD Integration**: GitHub Actions workflow

## Environment Support

### Development
- Docker Compose with hot reload
- Local database and Redis
- Debug configuration
- Volume mounting for live code changes

### Staging
- Production-like setup
- Monitoring and metrics
- Resource limits
- Test data and configurations

### Production
- Kubernetes or Docker Swarm
- High availability
- Auto-scaling
- Comprehensive monitoring
- Security hardening

## Scripts Overview

### build-and-push.sh
Builds and pushes container images with:
- Multi-platform support (AMD64/ARM64)
- Security scanning with Trivy
- Metadata generation
- Deployment file updates

### blue-green-deploy.sh
Automates blue-green deployments with:
- Health checks
- Traffic switching
- Rollback capabilities
- Status monitoring

### rollback.sh
Provides rollback options:
- Quick traffic rollback
- Full version rollback
- Checkpoint creation/restore
- Version history

### validate-deployment.sh
Comprehensive deployment validation:
- Pod health checks
- Service connectivity
- Ingress validation
- Database connectivity
- Resource usage monitoring

## Documentation

- [Deployment Guide](docs/DEPLOYMENT.md) - Complete deployment instructions
- [Operations Runbook](docs/OPERATIONS.md) - Operational procedures and troubleshooting

## Requirements

- Docker and Docker Compose
- Kubernetes cluster (for production)
- Helm 3+
- kubectl
- Container registry access

## Configuration

Copy `.env.example` to `.env` and configure:
- Application settings
- Database credentials
- Registry information
- Security keys

## Support

For issues and questions:
1. Check the [deployment guide](docs/DEPLOYMENT.md)
2. Review the [operations runbook](docs/OPERATIONS.md)
3. Create an issue in the repository
4. Contact the DevOps team

## License

[Your License Here]