# Deployment Guide

This guide covers the complete deployment process for the application, including development, staging, and production environments.

## Table of Contents

1. [Environment Configuration](#environment-configuration)
2. [Local Development](#local-development)
3. [Docker Compose Deployment](#docker-compose-deployment)
4. [Kubernetes Deployment](#kubernetes-deployment)
5. [Helm Deployment](#helm-deployment)
6. [Blue-Green Deployment](#blue-green-deployment)
7. [Rollback Procedures](#rollback-procedures)
8. [Monitoring and Observability](#monitoring-and-observability)
9. [Troubleshooting](#troubleshooting)

## Environment Configuration

### Environment Variables

The application uses environment variables for configuration. Copy `.env.example` to `.env` and customize:

```bash
cp .env.example .env
```

Key environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_NAME` | Application name | `app` |
| `NODE_ENV` | Node environment | `production` |
| `PORT` | Application port | `3000` |
| `DATABASE_URL` | PostgreSQL connection string | - |
| `REDIS_URL` | Redis connection string | - |
| `JWT_SECRET` | JWT signing secret | - |
| `ENCRYPTION_KEY` | Data encryption key | - |

### Environment-Specific Configurations

#### Development
- Hot reload enabled
- Debug logging
- Local database and Redis
- Port mapping for debugging

#### Staging
- Production-like configuration
- Monitoring enabled
- Limited resources
- Test data

#### Production
- Optimized for performance
- Full monitoring
- High availability
- Security hardening

## Local Development

### Prerequisites

- Docker and Docker Compose
- Node.js 18+
- Make (optional)

### Quick Start

```bash
# Clone the repository
git clone <repository-url>
cd <repository-name>

# Copy environment file
cp .env.example .env

# Start development environment
docker-compose up -d

# View logs
docker-compose logs -f app
```

### Development Workflow

```bash
# Start with override (development mode)
docker-compose up -d

# Rebuild after changes
docker-compose up -d --build

# Stop services
docker-compose down

# Clean up volumes
docker-compose down -v
```

## Docker Compose Deployment

### Development Profile

```bash
# Default development setup
docker-compose up -d

# With custom environment file
docker-compose --env-file .env.staging up -d
```

### Staging Profile

```bash
# Deploy to staging
docker-compose -f docker-compose.yml -f docker-compose.staging.yml up -d

# Scale services
docker-compose -f docker-compose.yml -f docker-compose.staging.yml up -d --scale app=2
```

### Production Considerations

For production, consider using:
- Docker Swarm or Kubernetes
- External database services
- Load balancers
- SSL certificates
- Monitoring stack

## Kubernetes Deployment

### Prerequisites

- Kubernetes cluster (v1.24+)
- kubectl configured
- Helm 3+
- Ingress controller
- Cert-manager (for SSL)

### Namespace Setup

```bash
# Create production namespace
kubectl apply -f k8s/namespace.yaml

# Set context
kubectl config set-context --current --namespace=app-prod
```

### Secrets Management

Create secrets from environment variables:

```bash
# Create secrets from .env file
kubectl create secret generic app-secrets \
  --from-env-file=.env \
  --namespace=app-prod \
  --dry-run=client -o yaml | kubectl apply -f -
```

### Deploy Application

```bash
# Deploy all resources
kubectl apply -f k8s/

# Check deployment status
kubectl get pods -n app-prod
kubectl get services -n app-prod
kubectl get ingress -n app-prod
```

### Horizontal Pod Autoscaling

The HPA configuration automatically scales the application based on CPU and memory usage:

```bash
# View HPA status
kubectl get hpa -n app-prod

# Test scaling
kubectl autoscale deployment app-deployment --cpu-percent=70 --min=2 --max=10 -n app-prod
```

## Helm Deployment

### Prerequisites

- Helm 3+
- Kubernetes cluster
- Tiller (if using Helm 2)

### Install Chart

```bash
# Add repository (if applicable)
helm repo add stable https://charts.helm.sh/stable

# Install/upgrade the chart
helm upgrade --install app ./helm \
  --namespace app-prod \
  --create-namespace \
  --set image.tag=v1.2.3 \
  --set ingress.hosts[0].host=yourdomain.com \
  --values helm/values.yaml
```

### Custom Values

Create a custom values file:

```yaml
# values-production.yaml
image:
  tag: "v1.2.3"

replicaCount: 5

resources:
  limits:
    cpu: 1000m
    memory: 1Gi
  requests:
    cpu: 500m
    memory: 512Mi

ingress:
  hosts:
    - host: yourdomain.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: app-tls
      hosts:
        - yourdomain.com

postgresql:
  auth:
    password: "your-secure-password"
  primary:
    persistence:
      size: 100Gi

redis:
  auth:
    password: "your-redis-password"
```

Deploy with custom values:

```bash
helm upgrade --install app ./helm \
  --namespace app-prod \
  --values helm/values-production.yaml
```

## Blue-Green Deployment

### Overview

Blue-green deployment maintains two identical production environments:
- **Blue**: Current live version
- **Green**: New version being deployed

Traffic is switched instantly between environments with zero downtime.

### Automated Deployment

```bash
# Deploy new version to staging
./scripts/blue-green-deploy.sh staging v1.2.3

# Deploy new version to production
./scripts/blue-green-deploy.sh production v1.2.3
```

### Manual Deployment Steps

1. **Deploy to Green Environment**
   ```bash
   helm install app-green ./helm \
     --namespace app-prod \
     --set image.tag=v1.2.3 \
     --set fullnameOverride=app-green
   ```

2. **Health Check**
   ```bash
   kubectl wait --for=condition=ready pod -l app=app-green -n app-prod --timeout=300s
   ```

3. **Switch Traffic**
   ```bash
   kubectl patch service app-active -n app-prod -p '{"spec":{"selector":{"version":"green"}}}'
   ```

4. **Cleanup Blue Environment**
   ```bash
   helm uninstall app-blue -n app-prod
   ```

### Deployment Validation

The deployment script includes automatic validation:

```bash
# Validate deployment manually
./scripts/validate-deployment.sh production 300
```

## Rollback Procedures

### Quick Rollback (Traffic Switch)

```bash
# Quick rollback to previous version
./scripts/rollback.sh quick production
```

### Full Rollback (Specific Version)

```bash
# Rollback to specific tag
./scripts/rollback.sh full production v1.2.2
```

### Rollback from Checkpoint

```bash
# Create checkpoint before deployment
./scripts/rollback.sh checkpoint production

# Restore from checkpoint
./scripts/rollback.sh restore production rollback-checkpoint-20231101-143022
```

### Manual Rollback

1. **Identify Previous Version**
   ```bash
   helm history app -n app-prod
   ```

2. **Rollback to Previous Release**
   ```bash
   helm rollback app 1 -n app-prod
   ```

3. **Verify Rollback**
   ```bash
   kubectl get pods -n app-prod
   ./scripts/validate-deployment.sh production
   ```

## Monitoring and Observability

### Health Endpoints

- `/health` - Basic health check
- `/ready` - Readiness probe
- `/metrics` - Prometheus metrics

### Logging

Application logs are structured and include:
- Request ID
- Timestamp
- Log level
- Service name
- Correlation ID

### Metrics Collection

The application exposes Prometheus metrics on `/metrics`:

```bash
# Access metrics locally
kubectl port-forward -n app-prod deployment/app-deployment 9090:3000
curl http://localhost:9090/metrics
```

### Monitoring Stack

For production, deploy a monitoring stack:

```bash
# Prometheus and Grafana
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace
```

## Troubleshooting

### Common Issues

#### Pod Not Starting

```bash
# Check pod status
kubectl describe pod <pod-name> -n app-prod

# Check logs
kubectl logs <pod-name> -n app-prod

# Check events
kubectl get events -n app-prod --sort-by='.lastTimestamp'
```

#### Service Not Accessible

```bash
# Check service endpoints
kubectl get endpoints <service-name> -n app-prod

# Test service connectivity
kubectl run test-pod --image=curlimages/curl -it --rm -- /bin/sh
curl http://<service-name>.<namespace>.svc.cluster.local
```

#### Ingress Not Working

```bash
# Check ingress status
kubectl describe ingress <ingress-name> -n app-prod

# Check ingress controller logs
kubectl logs -n ingress-nginx deployment/ingress-nginx-controller
```

#### Database Connection Issues

```bash
# Test database connectivity
kubectl exec -it <postgres-pod> -n app-prod -- psql -U appuser -d app

# Check database logs
kubectl logs <postgres-pod> -n app-prod
```

### Performance Issues

#### High CPU Usage

```bash
# Check resource usage
kubectl top pods -n app-prod

# Get detailed metrics
kubectl describe pod <pod-name> -n app-prod
```

#### Memory Leaks

```bash
# Check memory usage
kubectl top pods -n app-prod

# Get container stats
kubectl exec <pod-name> -n app-prod -- cat /sys/fs/cgroup/memory/memory.usage_in_bytes
```

### Security Issues

#### Vulnerability Scanning

```bash
# Scan Docker image
trivy image your-registry/app:v1.2.3

# Scan running pods
kubectl get pods -n app-prod -o json | kubectl scan -
```

#### Access Issues

```bash
# Check RBAC permissions
kubectl auth can-i get pods --as=system:serviceaccount:app-prod:default -n app-prod

# Check network policies
kubectl get networkpolicy -n app-prod
```

## Best Practices

### Deployment

1. **Always test in staging first**
2. **Use semantic versioning**
3. **Create rollback checkpoints**
4. **Monitor deployment health**
5. **Validate after deployment**

### Security

1. **Use secrets for sensitive data**
2. **Enable network policies**
3. **Regular security scans**
4. **Keep dependencies updated**
5. **Use least privilege access**

### Performance

1. **Set appropriate resource limits**
2. **Enable horizontal pod autoscaling**
3. **Use persistent storage for databases**
4. **Monitor resource usage**
5. **Optimize container images**

### Reliability

1. **Implement health checks**
2. **Use readiness and liveness probes**
3. **Configure proper termination handling**
4. **Set up alerting**
5. **Document runbooks**

## Emergency Procedures

### Complete Outage

1. **Identify the issue**
2. **Check system status**
3. **If needed, rollback immediately**
4. **Communicate with stakeholders**
5. **Document the incident**

### Database Corruption

1. **Stop application**
2. **Restore from backup**
3. **Verify data integrity**
4. **Restart application**
5. **Monitor closely**

### Security Breach

1. **Isolate affected systems**
2. **Rotate all secrets**
3. **Audit access logs**
4. **Patch vulnerabilities**
5. **Report to security team**

For additional support, refer to the [Operations Runbook](./OPERATIONS.md) or contact the DevOps team.