#!/bin/bash

# Blue-Green Deployment Script
# Usage: ./scripts/blue-green-deploy.sh [environment] [tag]
# Example: ./scripts/blue-green-deploy.sh production v1.2.3

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENVIRONMENT="${1:-staging}"
TAG="${2:-latest}"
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
    
    if ! command -v helm &> /dev/null; then
        log_error "helm is not installed or not in PATH"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Get current active color (blue or green)
get_active_color() {
    local active_service=$(kubectl get service "${APP_NAME}-active" -n "${NAMESPACE}" --no-headers 2>/dev/null || echo "")
    
    if [[ -z "$active_service" ]]; then
        echo "blue"  # Default to blue for first deployment
    else
        local selector=$(kubectl get service "${APP_NAME}-active" -n "${NAMESPACE}" -o jsonpath='{.spec.selector.color}' 2>/dev/null || echo "blue")
        echo "$selector"
    fi
}

# Deploy new version to inactive color
deploy_to_inactive() {
    local active_color=$(get_active_color)
    local inactive_color="green"
    
    if [[ "$active_color" == "green" ]]; then
        inactive_color="blue"
    fi
    
    log_info "Active color: ${active_color}, deploying to inactive color: ${inactive_color}"
    
    # Update Helm values with new color and tag
    helm upgrade --install "${APP_NAME}-${inactive_color}" \
        ./helm \
        --namespace "${NAMESPACE}" \
        --create-namespace \
        --set image.tag="${TAG}" \
        --set fullnameOverride="${APP_NAME}-${inactive_color}" \
        --set service.name="${APP_NAME}-${inactive_color}" \
        --set podLabels.color="${inactive_color}" \
        --set ingress.enabled=false \
        --wait \
        --timeout=10m
    
    log_success "Deployment to ${inactive_color} completed"
}

# Health check for new deployment
health_check() {
    local active_color=$(get_active_color)
    local inactive_color="green"
    
    if [[ "$active_color" == "green" ]]; then
        inactive_color="blue"
    fi
    
    log_info "Performing health check on ${inactive_color} deployment..."
    
    # Wait for pods to be ready
    kubectl wait --for=condition=ready pod -l "color=${inactive_color}" -n "${NAMESPACE}" --timeout=300s
    
    # Get service URL for health check
    local service_name="${APP_NAME}-${inactive_color}"
    local pod_name=$(kubectl get pods -n "${NAMESPACE}" -l "color=${inactive_color}" -o jsonpath='{.items[0].metadata.name}')
    
    # Port forward to check health endpoint
    kubectl port-forward -n "${NAMESPACE}" "$pod_name" 8080:3000 &
    local pf_pid=$!
    
    sleep 5
    
    # Perform health check
    local health_status=0
    if curl -f http://localhost:8080/health &>/dev/null; then
        health_status=1
    fi
    
    # Clean up port forward
    kill $pf_pid 2>/dev/null || true
    
    if [[ $health_status -eq 1 ]]; then
        log_success "Health check passed for ${inactive_color} deployment"
        return 0
    else
        log_error "Health check failed for ${inactive_color} deployment"
        return 1
    fi
}

# Switch traffic to new deployment
switch_traffic() {
    local active_color=$(get_active_color)
    local inactive_color="green"
    
    if [[ "$active_color" == "green" ]]; then
        inactive_color="blue"
    fi
    
    log_info "Switching traffic from ${active_color} to ${inactive_color}..."
    
    # Update active service to point to new deployment
    kubectl patch service "${APP_NAME}-active" -n "${NAMESPACE}" -p '{"spec":{"selector":{"color":"'"${inactive_color}"'"}}}' || \
    kubectl create service clusterip "${APP_NAME}-active" -n "${NAMESPACE}" --tcp=80:3000 --selector="color=${inactive_color}" --dry-run=client -o yaml | kubectl apply -f -
    
    log_success "Traffic switched to ${inactive_color} deployment"
}

# Cleanup old deployment
cleanup_old_deployment() {
    local active_color=$(get_active_color)
    local old_color="green"
    
    if [[ "$active_color" == "green" ]]; then
        old_color="blue"
    fi
    
    log_info "Cleaning up old ${old_color} deployment..."
    
    # Uninstall old Helm release
    helm uninstall "${APP_NAME}-${old_color}" -n "${NAMESPACE}" || true
    
    log_success "Old deployment cleaned up"
}

# Rollback function
rollback() {
    local active_color=$(get_active_color)
    local rollback_color="green"
    
    if [[ "$active_color" == "green" ]]; then
        rollback_color="blue"
    fi
    
    log_warning "Rolling back to ${rollback_color} deployment..."
    
    # Switch traffic back to previous deployment
    kubectl patch service "${APP_NAME}-active" -n "${NAMESPACE}" -p '{"spec":{"selector":{"color":"'"${rollback_color}"'"}}}'
    
    log_success "Rollback completed"
}

# Main deployment function
deploy() {
    log_info "Starting blue-green deployment to ${ENVIRONMENT} with tag ${TAG}"
    
    check_prerequisites
    
    # Deploy to inactive environment
    deploy_to_inactive
    
    # Perform health check
    if ! health_check; then
        log_error "Health check failed. Deployment aborted."
        log_info "To rollback manually, run: ${SCRIPT_DIR}/blue-green-deploy.sh rollback ${ENVIRONMENT}"
        exit 1
    fi
    
    # Switch traffic
    switch_traffic
    
    # Cleanup old deployment
    cleanup_old_deployment
    
    log_success "Blue-green deployment completed successfully!"
}

# Rollback function
rollback_deployment() {
    log_info "Starting rollback for ${ENVIRONMENT}..."
    rollback
    log_success "Rollback completed successfully!"
}

# Show status
show_status() {
    log_info "Current deployment status for ${ENVIRONMENT}:"
    
    local active_color=$(get_active_color)
    echo "Active color: ${active_color}"
    
    kubectl get pods -n "${NAMESPACE}" -l "color=${active_color}" --no-headers
    kubectl get service "${APP_NAME}-active" -n "${NAMESPACE}" -o yaml | grep -A 5 selector
}

# Parse command line arguments
case "${1:-}" in
    "rollback")
        rollback_deployment
        ;;
    "status")
        show_status
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [command] [environment] [tag]"
        echo ""
        echo "Commands:"
        echo "  deploy      Deploy new version (default)"
        echo "  rollback    Rollback to previous version"
        echo "  status      Show current deployment status"
        echo "  help        Show this help message"
        echo ""
        echo "Examples:"
        echo "  $0 deploy production v1.2.3"
        echo "  $0 rollback production"
        echo "  $0 status production"
        ;;
    "")
        deploy
        ;;
    *)
        if [[ $# -ge 2 ]]; then
            deploy
        else
            log_error "Invalid arguments. Use '$0 help' for usage information."
            exit 1
        fi
        ;;
esac