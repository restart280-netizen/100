# Operations Runbook

This runbook provides step-by-step procedures for managing the application in production.

## Table of Contents

1. [Daily Operations](#daily-operations)
2. [Scaling Procedures](#scaling-procedures)
3. [Backup and Recovery](#backup-and-recovery)
4. [Security Operations](#security-operations)
5. [Performance Tuning](#performance-tuning)
6. [Incident Response](#incident-response)
7. [Maintenance Procedures](#maintenance-procedures)
8. [Monitoring and Alerting](#monitoring-and-alerting)

## Daily Operations

### Morning Checklist

```bash
# Check system status
kubectl get pods -n app-prod
kubectl get hpa -n app-prod

# Check resource usage
kubectl top pods -n app-prod
kubectl top nodes

# Review recent deployments
helm history app -n app-prod

# Check error rates
kubectl logs -n app-prod deployment/app-deployment --since=1h | grep ERROR

# Verify backups
kubectl get cronjobs -n app-prod
```

### Health Verification

```bash
# Run comprehensive health check
./scripts/validate-deployment.sh production 60

# Check database connectivity
kubectl exec -it deployment/postgres -n app-prod -- pg_isready

# Check Redis connectivity
kubectl exec -it deployment/redis -n app-prod -- redis-cli ping

# Verify SSL certificates
kubectl get certificate -n app-prod
```

### Log Review

```bash
# Application logs
kubectl logs -n app-prod deployment/app-deployment --tail=100

# Database logs
kubectl logs -n app-prod deployment/postgres --tail=100

# Ingress logs
kubectl logs -n ingress-nginx deployment/ingress-nginx-controller --tail=100

# System events
kubectl get events -n app-prod --sort-by='.lastTimestamp' | tail -20
```

## Scaling Procedures

### Manual Scaling

```bash
# Scale application pods
kubectl scale deployment app-deployment --replicas=5 -n app-prod

# Scale database (if using stateful set)
kubectl scale statefulset postgres --replicas=3 -n app-prod

# Verify scaling
kubectl get pods -n app-prod -w
```

### Auto-scaling Configuration

```bash
# Update HPA configuration
kubectl patch hpa app-hpa -n app-prod -p '{"spec":{"minReplicas":3,"maxReplicas":20}}'

# Set custom metrics scaling
kubectl patch hpa app-hpa -n app-prod -p '{"spec":{"metrics":[{"type":"Resource","resource":{"name":"cpu","target":{"type":"Utilization","averageUtilization":60}}}]}}'
```

### Database Scaling

#### Read Replicas

```bash
# Deploy read replica
helm upgrade app ./helm \
  --namespace app-prod \
  --set postgresql.readReplicas.replicaCount=2 \
  --set postgresql.readReplicas.resources.requests.memory=512Mi
```

#### Connection Pooling

```bash
# Deploy PgBouncer
helm install pgbouncer bitnami/pgbouncer \
  --namespace app-prod \
  --set postgresql.host=app-postgresql \
  --set postgresql.database=app \
  --set maxClientConn=100
```

## Backup and Recovery

### Database Backups

#### Automated Backups

```yaml
# backup-cronjob.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postgres-backup
  namespace: app-prod
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: postgres-backup
            image: postgres:15-alpine
            command:
            - /bin/bash
            - -c
            - |
              pg_dump -h app-postgresql -U appuser app | \
              gzip > /backup/backup-$(date +%Y%m%d-%H%M%S).sql.gz
            env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: app-secrets
                  key: POSTGRES_PASSWORD
            volumeMounts:
            - name: backup-storage
              mountPath: /backup
          volumes:
          - name: backup-storage
            persistentVolumeClaim:
              claimName: backup-pvc
          restartPolicy: OnFailure
```

#### Manual Backup

```bash
# Create manual backup
kubectl exec -it deployment/postgres -n app-prod -- \
  pg_dump -U appuser app | gzip > backup-$(date +%Y%m%d).sql.gz

# Backup to cloud storage
kubectl exec -it deployment/postgres -n app-prod -- \
  pg_dump -U appuser app | \
  gzip | \
  aws s3 cp - s3://backups/app/backup-$(date +%Y%m%d).sql.gz
```

### Disaster Recovery

#### Full System Restore

```bash
# 1. Stop application
kubectl scale deployment app-deployment --replicas=0 -n app-prod

# 2. Restore database
kubectl exec -it deployment/postgres -n app-prod -- \
  psql -U appuser -d app < backup-20231101.sql

# 3. Verify data integrity
kubectl exec -it deployment/postgres -n app-prod -- \
  psql -U appuser -d app -c "SELECT COUNT(*) FROM users;"

# 4. Restart application
kubectl scale deployment app-deployment --replicas=3 -n app-prod

# 5. Verify system health
./scripts/validate-deployment.sh production
```

#### Point-in-Time Recovery

```bash
# Enable WAL archiving in PostgreSQL
kubectl patch configmap postgresql-config -n app-prod -p '{"data":{"postgresql.conf":"wal_level = replica\narchive_mode = on\narchive_command = 'cp %p /archive/%f'"}}'

# Restore to specific time
kubectl exec -it deployment/postgres -n app-prod -- \
  pg_basebackup -h localhost -D /backup/base -U appuser -v -P -W
```

## Security Operations

### Secret Rotation

```bash
# Database password rotation
kubectl create secret generic app-secrets-new \
  --from-literal=POSTGRES_PASSWORD=$(openssl rand -base64 32) \
  --namespace=app-prod \
  --dry-run=client -o yaml | kubectl apply -f -

# Update database password
kubectl exec -it deployment/postgres -n app-prod -- \
  psql -U postgres -c "ALTER USER appuser PASSWORD '$NEW_PASSWORD';"

# Restart application pods
kubectl rollout restart deployment/app-deployment -n app-prod

# Clean up old secret
kubectl delete secret app-secrets-old -n app-prod
```

### Certificate Management

```bash
# Check certificate expiration
kubectl get certificate -n app-prod -o wide

# Force certificate renewal
kubectl delete certificate app-tls -n app-prod
kubectl annotate ingress app-ingress -n app-prod \
  cert-manager.io/issuer=letsencrypt-prod --overwrite

# Verify new certificate
kubectl describe certificate app-tls -n app-prod
```

### Access Control

```bash
# Review current RBAC
kubectl get roles,rolebindings -n app-prod
kubectl auth can-i --list --as=system:serviceaccount:app-prod:default

# Create restricted service account
kubectl create serviceaccount app-restricted -n app-prod
kubectl create role app-role -n app-prod \
  --verb=get,list,watch \
  --resource=pods,services,configmaps
kubectl create rolebinding app-binding -n app-prod \
  --role=app-role \
  --serviceaccount=app-prod:app-restricted
```

## Performance Tuning

### Application Optimization

```bash
# Update resource limits
kubectl patch deployment app-deployment -n app-prod -p '{"spec":{"template":{"spec":{"containers":[{"name":"app","resources":{"limits":{"cpu":"1000m","memory":"1Gi"}}}]}}}}'

# Enable performance monitoring
kubectl patch deployment app-deployment -n app-prod -p '{"spec":{"template":{"spec":{"containers":[{"name":"app","env":[{"name":"NODE_OPTIONS","value":"--max-old-space-size=1024"}]}]}}}}'
```

### Database Optimization

```bash
# Connect to database
kubectl exec -it deployment/postgres -n app-prod -- psql -U appuser -d app

# Analyze query performance
EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com';

# Create indexes
CREATE INDEX CONCURRENTLY idx_users_email ON users(email);

# Update statistics
ANALYZE;

# Check slow queries
SELECT query, mean_time, calls FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;
```

### Caching Strategy

```bash
# Deploy Redis cluster
helm upgrade app ./helm \
  --namespace app-prod \
  --set redis.cluster.enabled=true \
  --set redis.cluster.slaveCount=3

# Configure application caching
kubectl patch configmap app-config -n app-prod -p '{"data":{"CACHE_TTL":"300","CACHE_STRATEGY":"write-through"}}'
```

## Incident Response

### Severity Levels

#### P0 - Critical (Complete Outage)
- **Response Time**: 5 minutes
- **Resolution Time**: 1 hour
- **Escalation**: Immediate

#### P1 - High (Major Impact)
- **Response Time**: 15 minutes
- **Resolution Time**: 4 hours
- **Escalation**: 30 minutes

#### P2 - Medium (Partial Impact)
- **Response Time**: 1 hour
- **Resolution Time**: 24 hours
- **Escalation**: 4 hours

#### P3 - Low (Minor Impact)
- **Response Time**: 4 hours
- **Resolution Time**: 1 week
- **Escalation**: 24 hours

### Incident Response Process

#### 1. Detection and Triage

```bash
# Check system status
./scripts/validate-deployment.sh production 60

# Identify affected services
kubectl get pods -n app-prod --field-selector=status.phase!=Running

# Check error rates
kubectl logs -n app-prod deployment/app-deployment --since=10m | grep ERROR | wc -l
```

#### 2. Containment

```bash
# Scale down affected services
kubectl scale deployment app-deployment --replicas=0 -n app-prod

# Enable maintenance mode
kubectl patch deployment app-deployment -n app-prod -p '{"spec":{"template":{"spec":{"containers":[{"name":"app","env":[{"name":"MAINTENANCE_MODE","value":"true"}]}]}}}}'

# Isolate from traffic
kubectl patch service app-service -n app-prod -p '{"spec":{"selector":{"app":"maintenance"}}}'
```

#### 3. Investigation

```bash
# Collect diagnostic data
kubectl top pods -n app-prod > diagnostics/pods-usage.txt
kubectl describe pod <affected-pod> -n app-prod > diagnostics/pod-describe.txt
kubectl logs <affected-pod> -n app-prod --since=1h > diagnostics/pod-logs.txt

# Check recent changes
helm history app -n app-prod
kubectl get events -n app-prod --since=1h
```

#### 4. Resolution

```bash
# Apply fix
helm upgrade app ./helm --namespace app-prod --set image.tag=v1.2.4-hotfix

# Verify fix
./scripts/validate-deployment.sh production 300

# Restore normal operations
kubectl scale deployment app-deployment --replicas=3 -n app-prod
```

#### 5. Post-Incident

```bash
# Create incident report
mkdir -p incidents/$(date +%Y%m%d)
cat > incidents/$(date +%Y%m%d)/incident-$(date +%H%M).md << EOF
# Incident Report

## Summary
[Brief description of the incident]

## Timeline
- [Time]: Detection
- [Time]: Containment
- [Time]: Resolution

## Impact
- Affected services: [list]
- Duration: [time]
- User impact: [description]

## Root Cause
[Analysis of what went wrong]

## Resolution
[Steps taken to fix]

## Prevention
[Actions to prevent recurrence]
EOF
```

## Maintenance Procedures

### Scheduled Maintenance

#### Pre-Maintenance Checklist

```bash
# Create maintenance checkpoint
./scripts/rollback.sh checkpoint production

# Notify users
curl -X POST "${STATUS_PAGE_WEBHOOK}" \
  -H "Content-Type: application/json" \
  -d '{"status":"maintenance","message":"Scheduled maintenance in progress"}'

# Scale down non-critical services
kubectl scale deployment app-deployment --replicas=1 -n app-prod
```

#### Maintenance Window

```bash
# Apply updates
helm upgrade app ./helm --namespace app-prod --set image.tag=v1.3.0

# Database maintenance
kubectl exec -it deployment/postgres -n app-prod -- psql -U appuser -d app -c "VACUUM ANALYZE;"

# System updates
kubectl rollout restart deployment/app-deployment -n app-prod
```

#### Post-Maintenance

```bash
# Restore normal operations
kubectl scale deployment app-deployment --replicas=3 -n app-prod

# Verify system health
./scripts/validate-deployment.sh production 600

# Update status page
curl -X POST "${STATUS_PAGE_WEBHOOK}" \
  -H "Content-Type: application/json" \
  -d '{"status":"operational","message":"Maintenance completed"}'
```

### Rolling Updates

```bash
# Perform rolling update
helm upgrade app ./helm --namespace app-prod --set image.tag=v1.2.5

# Monitor rollout
kubectl rollout status deployment/app-deployment -n app-prod --timeout=600s

# Check for issues
kubectl get pods -n app-prod -w
```

## Monitoring and Alerting

### Key Metrics

#### Application Metrics
- Request rate
- Error rate
- Response time
- Throughput

#### Infrastructure Metrics
- CPU usage
- Memory usage
- Disk usage
- Network I/O

#### Database Metrics
- Connection count
- Query performance
- Replication lag
- Storage usage

### Alert Configuration

#### Prometheus Rules

```yaml
# prometheus-rules.yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: app-alerts
  namespace: app-prod
spec:
  groups:
  - name: app.rules
    rules:
    - alert: HighErrorRate
      expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "High error rate detected"
        
    - alert: HighCPUUsage
      expr: rate(container_cpu_usage_seconds_total[5m]) > 0.8
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "High CPU usage"
```

### Log Aggregation

```bash
# Deploy Fluentd for log aggregation
helm install fluentd bitnami/fluentd \
  --namespace logging \
  --create-namespace \
  --set elasticsearch.hosts[0]=elasticsearch.logging.svc.cluster.local
```

### Health Monitoring

```bash
# Create health check cronjob
apiVersion: batch/v1
kind: CronJob
metadata:
  name: health-check
  namespace: app-prod
spec:
  schedule: "*/5 * * * *"  # Every 5 minutes
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: health-check
            image: curlimages/curl
            command:
            - /bin/sh
            - -c
            - |
              if ! curl -f http://app-service/health; then
                echo "Health check failed" >&2
                exit 1
              fi
          restartPolicy: OnFailure
```

## Emergency Contacts

### Primary Contacts
- **DevOps Lead**: [email] | [phone]
- **Engineering Lead**: [email] | [phone]
- **Product Manager**: [email] | [phone]

### Escalation Contacts
- **CTO**: [email] | [phone]
- **CEO**: [email] | [phone]

### External Contacts
- **Cloud Provider**: [support hotline]
- **Security Team**: [email] | [phone]
- **Legal Counsel**: [email] | [phone]

## Runbook Maintenance

### Monthly Review
- Update contact information
- Review incident reports
- Update procedures based on lessons learned
- Validate backup and recovery procedures

### Quarterly Review
- Update scaling procedures
- Review security policies
- Update monitoring thresholds
- Conduct disaster recovery drill

### Annual Review
- Complete runbook overhaul
- Update architecture diagrams
- Review compliance requirements
- Update emergency procedures

For additional information or support, contact the DevOps team or refer to the [Deployment Guide](./DEPLOYMENT.md).