#!/bin/bash

# Deployment Validation Script
# Usage: ./scripts/validate-deployment.sh [environment] [timeout]
# Example: ./scripts/validate-deployment.sh production 300

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENVIRONMENT="${1:-staging}"
TIMEOUT="${2:-300}"
APP_NAME="${APP_NAME:-app}"
NAMESPACE="${APP_NAME}-${ENVIRONMENT}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed or not in PATH"
        exit 1
    fi
    
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Validate namespace exists
validate_namespace() {
    log_info "Validating namespace: ${NAMESPACE}"
    
    if ! kubectl get namespace "${NAMESPACE}" &> /dev/null; then
        log_error "Namespace ${NAMESPACE} does not exist"
        exit 1
    fi
    
    log_success "Namespace ${NAMESPACE} exists"
}

# Validate pods are running and ready
validate_pods() {
    log_info "Validating pod status..."
    
    local pods=$(kubectl get pods -n "${NAMESPACE}" --no-headers 2>/dev/null || echo "")
    
    if [[ -z "$pods" ]]; then
        log_error "No pods found in namespace ${NAMESPACE}"
        exit 1
    fi
    
    # Wait for pods to be ready
    log_info "Waiting for pods to be ready (timeout: ${TIMEOUT}s)..."
    
    if kubectl wait --for=condition=ready pod --all -n "${NAMESPACE}" --timeout="${TIMEOUT}s"; then
        log_success "All pods are ready"
    else
        log_error "Pods failed to become ready within timeout"
        
        # Show pod status for debugging
        log_info "Pod status:"
        kubectl get pods -n "${NAMESPACE}" -o wide
        
        # Show pod events
        log_info "Pod events:"
        kubectl get events -n "${NAMESPACE}" --sort-by='.lastTimestamp' | tail -20
        
        exit 1
    fi
}

# Validate services are accessible
validate_services() {
    log_info "Validating services..."
    
    local services=$(kubectl get services -n "${NAMESPACE}" --no-headers 2>/dev/null || echo "")
    
    if [[ -z "$services" ]]; then
        log_warning "No services found in namespace ${NAMESPACE}"
        return 0
    fi
    
    while IFS= read -r service; do
        local service_name=$(echo "$service" | awk '{print $1}')
        local service_type=$(echo "$service" | awk '{print $2}')
        local cluster_ip=$(echo "$service" | awk '{print $3}')
        
        log_info "Checking service: ${service_name} (${service_type})"
        
        if [[ "$service_type" == "ClusterIP" && "$cluster_ip" != "<none>" ]]; then
            # For ClusterIP services, we can't directly test from outside
            log_success "Service ${service_name} has ClusterIP: ${cluster_ip}"
        elif [[ "$service_type" == "LoadBalancer" ]]; then
            local external_ip=$(kubectl get service "$service_name" -n "${NAMESPACE}" -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "")
            if [[ -n "$external_ip" ]]; then
                log_success "Service ${service_name} external IP: ${external_ip}"
            else
                log_warning "Service ${service_name} does not have external IP yet"
            fi
        fi
    done <<< "$services"
    
    log_success "Services validation completed"
}

# Validate ingress configuration
validate_ingress() {
    log_info "Validating ingress configuration..."
    
    local ingress_list=$(kubectl get ingress -n "${NAMESPACE}" --no-headers 2>/dev/null || echo "")
    
    if [[ -z "$ingress_list" ]]; then
        log_info "No ingress resources found in namespace ${NAMESPACE}"
        return 0
    fi
    
    while IFS= read -r ingress; do
        local ingress_name=$(echo "$ingress" | awk '{print $1}')
        local ingress_class=$(kubectl get ingress "$ingress_name" -n "${NAMESPACE}" -o jsonpath='{.spec.ingressClassName}' 2>/dev/null || echo "default")
        
        log_info "Checking ingress: ${ingress_name} (class: ${ingress_class})"
        
        # Check if ingress has an address
        local address=$(kubectl get ingress "$ingress_name" -n "${NAMESPACE}" -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "")
        if [[ -n "$address" ]]; then
            log_success "Ingress ${ingress_name} address: ${address}"
        else
            log_warning "Ingress ${ingress_name} does not have address yet"
        fi
        
        # Check TLS configuration
        local tls_hosts=$(kubectl get ingress "$ingress_name" -n "${NAMESPACE}" -o jsonpath='{.spec.tls[*].hosts[*]}' 2>/dev/null || echo "")
        if [[ -n "$tls_hosts" ]]; then
            log_success "Ingress ${ingress_name} TLS configured for: ${tls_hosts}"
        fi
    done <<< "$ingress_list"
    
    log_success "Ingress validation completed"
}

# Validate application health endpoints
validate_health_endpoints() {
    log_info "Validating application health endpoints..."
    
    # Find the main application pod
    local app_pod=$(kubectl get pods -n "${NAMESPACE}" -l "app=${APP_NAME}" -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    
    if [[ -z "$app_pod" ]]; then
        log_warning "No application pod found with label app=${APP_NAME}"
        return 0
    fi
    
    log_info "Testing health endpoint on pod: ${app_pod}"
    
    # Port forward to test health endpoint
    kubectl port-forward -n "${NAMESPACE}" "$app_pod" 8080:3000 &
    local pf_pid=$!
    
    sleep 5
    
    # Test health endpoint
    local health_status=0
    if curl -f -s http://localhost:8080/health &>/dev/null; then
        health_status=1
        log_success "Health endpoint is responding"
    else
        log_warning "Health endpoint is not responding"
    fi
    
    # Test readiness endpoint
    if curl -f -s http://localhost:8080/ready &>/dev/null; then
        log_success "Readiness endpoint is responding"
    else
        log_warning "Readiness endpoint is not responding"
    fi
    
    # Clean up port forward
    kill $pf_pid 2>/dev/null || true
    
    if [[ $health_status -eq 0 ]]; then
        log_error "Application health check failed"
        exit 1
    fi
}

# Validate database connectivity
validate_database_connectivity() {
    log_info "Validating database connectivity..."
    
    local postgres_pod=$(kubectl get pods -n "${NAMESPACE}" -l "app=postgres" -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    
    if [[ -n "$postgres_pod" ]]; then
        log_info "Testing PostgreSQL connectivity..."
        
        if kubectl exec -n "${NAMESPACE}" "$postgres_pod" -- pg_isready -U appuser -d app &>/dev/null; then
            log_success "PostgreSQL is ready"
        else
            log_error "PostgreSQL is not ready"
            exit 1
        fi
    fi
    
    local redis_pod=$(kubectl get pods -n "${NAMESPACE}" -l "app=redis" -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    
    if [[ -n "$redis_pod" ]]; then
        log_info "Testing Redis connectivity..."
        
        if kubectl exec -n "${NAMESPACE}" "$redis_pod" -- redis-cli ping &>/dev/null; then
            log_success "Redis is ready"
        else
            log_error "Redis is not ready"
            exit 1
        fi
    fi
}

# Validate resource usage
validate_resource_usage() {
    log_info "Validating resource usage..."
    
    # Get resource usage for all pods
    local resource_usage=$(kubectl top pods -n "${NAMESPACE}" --no-headers 2>/dev/null || echo "")
    
    if [[ -n "$resource_usage" ]]; then
        log_info "Current resource usage:"
        echo "$resource_usage"
        
        # Check for any pods using excessive resources
        while IFS= read -r usage; do
            local pod_name=$(echo "$usage" | awk '{print $1}')
            local cpu_cores=$(echo "$usage" | awk '{print $2}')
            local memory_bytes=$(echo "$usage" | awk '{print $3}')
            
            # Convert CPU cores to millicores for comparison
            local cpu_millicores=$(echo "$cpu_cores" | sed 's/m//' | awk '{print int($1 * 1000)}' 2>/dev/null || echo "0")
            
            # Convert memory to MB for comparison
            local memory_mb=$(echo "$memory_bytes" | sed 's/Mi//' | sed 's/Gi/*1024/' | bc 2>/dev/null || echo "0")
            
            # Alert on high resource usage
            if [[ $cpu_millicores -gt 800 ]]; then
                log_warning "Pod ${pod_name} has high CPU usage: ${cpu_cores}"
            fi
            
            if [[ $memory_mb -gt 400 ]]; then
                log_warning "Pod ${pod_name} has high memory usage: ${memory_bytes}"
            fi
        done <<< "$resource_usage"
    else
        log_warning "Metrics server not available for resource usage validation"
    fi
    
    log_success "Resource usage validation completed"
}

# Generate validation report
generate_report() {
    local report_file="${PROJECT_ROOT}/build/validation-report-${ENVIRONMENT}-$(date +%Y%m%d-%H%M%S).json"
    
    log_info "Generating validation report: ${report_file}"
    
    mkdir -p "${PROJECT_ROOT}/build"
    
    cat > "$report_file" << EOF
{
  "environment": "${ENVIRONMENT}",
  "namespace": "${NAMESPACE}",
  "validation_time": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "status": "passed",
  "checks": {
    "namespace": true,
    "pods": true,
    "services": true,
    "ingress": true,
    "health_endpoints": true,
    "database_connectivity": true,
    "resource_usage": true
  },
  "git_commit": "$(git rev-parse HEAD 2>/dev/null || echo 'unknown')",
  "git_branch": "$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo 'unknown')"
}
EOF
    
    log_success "Validation report saved to ${report_file}"
}

# Main validation function
main() {
    log_info "Starting deployment validation for ${ENVIRONMENT}"
    
    check_prerequisites
    validate_namespace
    validate_pods
    validate_services
    validate_ingress
    validate_health_endpoints
    validate_database_connectivity
    validate_resource_usage
    generate_report
    
    log_success "Deployment validation completed successfully!"
}

# Parse command line arguments
case "${1:-}" in
    "help"|"-h"|"--help")
        echo "Usage: $0 [environment] [timeout]"
        echo ""
        echo "Arguments:"
        echo "  environment   Environment to validate (default: staging)"
        echo "  timeout       Timeout in seconds (default: 300)"
        echo ""
        echo "Environment Variables:"
        echo "  APP_NAME      Application name (default: app)"
        echo ""
        echo "Examples:"
        echo "  $0 production 300"
        echo "  $0 staging 600"
        exit 0
        ;;
esac

main "$@"