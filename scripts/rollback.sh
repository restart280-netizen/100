#!/bin/bash

# Rollback Script
# Usage: ./scripts/rollback.sh [environment] [target_tag]
# Example: ./scripts/rollback.sh production v1.2.2

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENVIRONMENT="${1:-production}"
TARGET_TAG="${2:-}"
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

# Get current deployment info
get_current_deployment() {
    local current_release=$(helm list -n "${NAMESPACE}" -q | head -1)
    if [[ -z "$current_release" ]]; then
        log_error "No current deployment found in namespace ${NAMESPACE}"
        exit 1
    fi
    
    echo "$current_release"
}

# Get previous deployment versions
get_previous_versions() {
    log_info "Fetching previous deployment versions..."
    
    # Get history from Helm (if available)
    local helm_history=$(helm history "${APP_NAME}" -n "${NAMESPACE}" --output json 2>/dev/null || echo "[]")
    
    # Get available image tags from registry (this would need to be customized for your registry)
    log_info "Available image tags (last 10):"
    # This is a placeholder - customize based on your container registry
    echo "v1.2.3"
    echo "v1.2.2"
    echo "v1.2.1"
    echo "v1.2.0"
    echo "v1.1.0"
}

# Quick rollback (switch traffic)
quick_rollback() {
    log_info "Performing quick rollback (traffic switch)..."
    
    # Get current active color
    local active_service=$(kubectl get service "${APP_NAME}-active" -n "${NAMESPACE}" -o jsonpath='{.spec.selector.color}' 2>/dev/null || echo "")
    
    if [[ -z "$active_service" ]]; then
        log_error "Cannot determine current active deployment"
        exit 1
    fi
    
    local target_color="green"
    if [[ "$active_service" == "green" ]]; then
        target_color="blue"
    fi
    
    # Check if target deployment exists and is healthy
    local target_pods=$(kubectl get pods -n "${NAMESPACE}" -l "color=${target_color}" --no-headers 2>/dev/null || echo "")
    
    if [[ -z "$target_pods" ]]; then
        log_error "No ${target_color} deployment found for rollback"
        exit 1
    fi
    
    # Switch traffic
    kubectl patch service "${APP_NAME}-active" -n "${NAMESPACE}" -p '{"spec":{"selector":{"color":"'"${target_color}"'"}}}'
    
    log_success "Quick rollback completed. Traffic now routed to ${target_color} deployment"
}

# Full rollback to specific version
full_rollback() {
    local target_tag="$1"
    
    if [[ -z "$target_tag" ]]; then
        log_error "Target tag is required for full rollback"
        exit 1
    fi
    
    log_info "Performing full rollback to tag: ${target_tag}"
    
    # Deploy previous version to inactive color
    local active_color=$(kubectl get service "${APP_NAME}-active" -n "${NAMESPACE}" -o jsonpath='{.spec.selector.color}' 2>/dev/null || echo "blue")
    local inactive_color="green"
    
    if [[ "$active_color" == "green" ]]; then
        inactive_color="blue"
    fi
    
    # Deploy rollback version
    helm upgrade --install "${APP_NAME}-${inactive_color}" \
        ./helm \
        --namespace "${NAMESPACE}" \
        --set image.tag="${target_tag}" \
        --set fullnameOverride="${APP_NAME}-${inactive_color}" \
        --set service.name="${APP_NAME}-${inactive_color}" \
        --set podLabels.color="${inactive_color}" \
        --set ingress.enabled=false \
        --wait \
        --timeout=10m
    
    # Health check
    kubectl wait --for=condition=ready pod -l "color=${inactive_color}" -n "${NAMESPACE}" --timeout=300s
    
    # Switch traffic
    kubectl patch service "${APP_NAME}-active" -n "${NAMESPACE}" -p '{"spec":{"selector":{"color":"'"${inactive_color}"'"}}}'
    
    # Cleanup failed deployment
    helm uninstall "${APP_NAME}-${active_color}" -n "${NAMESPACE}" || true
    
    log_success "Full rollback to ${target_tag} completed"
}

# Create rollback checkpoint
create_checkpoint() {
    local timestamp=$(date +%Y%m%d-%H%M%S)
    local checkpoint_name="rollback-checkpoint-${timestamp}"
    
    log_info "Creating rollback checkpoint: ${checkpoint_name}"
    
    # Save current deployment state
    kubectl get deployment,service,configmap,secret -n "${NAMESPACE}" -o yaml > "/tmp/${checkpoint_name}.yaml"
    
    # Save Helm values
    local current_release=$(get_current_deployment)
    helm get values "$current_release" -n "${NAMESPACE}" > "/tmp/${checkpoint_name}-helm-values.yaml"
    
    log_success "Checkpoint created: /tmp/${checkpoint_name}.yaml"
}

# Restore from checkpoint
restore_checkpoint() {
    local checkpoint_name="$1"
    
    if [[ -z "$checkpoint_name" ]]; then
        log_error "Checkpoint name is required"
        exit 1
    fi
    
    log_info "Restoring from checkpoint: ${checkpoint_name}"
    
    local checkpoint_file="/tmp/${checkpoint_name}.yaml"
    local helm_values_file="/tmp/${checkpoint_name}-helm-values.yaml"
    
    if [[ ! -f "$checkpoint_file" ]]; then
        log_error "Checkpoint file not found: ${checkpoint_file}"
        exit 1
    fi
    
    # Apply saved state
    kubectl apply -f "$checkpoint_file" -n "${NAMESPACE}"
    
    # Restore Helm values if exists
    if [[ -f "$helm_values_file" ]]; then
        local current_release=$(get_current_deployment)
        helm upgrade "$current_release" -n "${NAMESPACE}" -f "$helm_values_file"
    fi
    
    log_success "Checkpoint restore completed"
}

# List available checkpoints
list_checkpoints() {
    log_info "Available checkpoints:"
    ls -la /tmp/rollback-checkpoint-*.yaml 2>/dev/null || log_info "No checkpoints found"
}

# Main rollback logic
main() {
    local command="${1:-quick}"
    
    check_prerequisites
    
    case "$command" in
        "quick")
            quick_rollback
            ;;
        "full")
            if [[ -z "${TARGET_TAG}" ]]; then
                log_error "Target tag is required for full rollback"
                log_info "Usage: $0 full ${ENVIRONMENT} <tag>"
                exit 1
            fi
            full_rollback "$TARGET_TAG"
            ;;
        "checkpoint")
            create_checkpoint
            ;;
        "restore")
            if [[ -z "${TARGET_TAG}" ]]; then
                log_error "Checkpoint name is required for restore"
                log_info "Usage: $0 restore ${ENVIRONMENT} <checkpoint_name>"
                exit 1
            fi
            restore_checkpoint "$TARGET_TAG"
            ;;
        "list")
            list_checkpoints
            ;;
        "versions")
            get_previous_versions
            ;;
        "help"|"-h"|"--help")
            echo "Usage: $0 [command] [environment] [tag|checkpoint_name]"
            echo ""
            echo "Commands:"
            echo "  quick       Quick rollback (switch traffic to previous deployment)"
            echo "  full        Full rollback to specific tag"
            echo "  checkpoint  Create rollback checkpoint"
            echo "  restore     Restore from checkpoint"
            echo "  list        List available checkpoints"
            echo "  versions    Show available previous versions"
            echo "  help        Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0 quick production"
            echo "  $0 full production v1.2.2"
            echo "  $0 checkpoint production"
            echo "  $0 restore production rollback-checkpoint-20231101-143022"
            echo "  $0 versions production"
            ;;
        *)
            log_error "Unknown command: $command"
            log_info "Use '$0 help' for usage information"
            exit 1
            ;;
    esac
}

main "$@"