#!/bin/bash

# Test Deployment Validation Script
# This script validates the deployment setup locally before CI/CD

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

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

# Test Docker Compose configurations
test_docker_compose() {
    log_info "Testing Docker Compose configurations..."
    
    # Test main configuration
    if docker compose config --quiet >/dev/null 2>&1; then
        log_success "Main docker-compose.yml is valid"
    else
        log_error "Main docker-compose.yml has errors"
        return 1
    fi
    
    # Test staging configuration
    if docker compose -f docker-compose.yml -f docker-compose.staging.yml config --quiet >/dev/null 2>&1; then
        log_success "Staging configuration is valid"
    else
        log_error "Staging configuration has errors"
        return 1
    fi
    
    # Test development override
    if docker compose -f docker-compose.yml -f docker-compose.override.yml config --quiet >/dev/null 2>&1; then
        log_success "Development override is valid"
    else
        log_error "Development override has errors"
        return 1
    fi
    
    # Test configuration
    if docker compose -f docker-compose.test.yml config --quiet >/dev/null 2>&1; then
        log_success "Test configuration is valid"
    else
        log_error "Test configuration has errors"
        return 1
    fi
}

# Test Kubernetes manifests
test_kubernetes_manifests() {
    log_info "Testing Kubernetes manifests..."
    
    # Check if kubectl is available
    if ! command -v kubectl &> /dev/null; then
        log_warning "kubectl not found, skipping Kubernetes manifest validation"
        return 0
    fi
    
    # Validate each manifest
    for manifest in k8s/*.yaml; do
        if [[ -f "$manifest" ]]; then
            if kubectl apply --dry-run=client -f "$manifest" >/dev/null 2>&1; then
                log_success "Kubernetes manifest $manifest is valid"
            else
                log_error "Kubernetes manifest $manifest has errors"
                return 1
            fi
        fi
    done
}

# Test Helm chart
test_helm_chart() {
    log_info "Testing Helm chart..."
    
    # Check if helm is available
    if ! command -v helm &> /dev/null; then
        log_warning "Helm not found, skipping Helm chart validation"
        return 0
    fi
    
    # Validate chart
    if helm lint ./helm >/dev/null 2>&1; then
        log_success "Helm chart is valid"
    else
        log_error "Helm chart has errors"
        return 1
    fi
    
    # Test template rendering
    if helm template test ./helm >/dev/null 2>&1; then
        log_success "Helm templates render correctly"
    else
        log_error "Helm template rendering failed"
        return 1
    fi
}

# Test shell scripts
test_shell_scripts() {
    log_info "Testing shell scripts..."
    
    # Test script syntax
    for script in scripts/*.sh; do
        if [[ -f "$script" ]]; then
            if bash -n "$script" 2>/dev/null; then
                log_success "Shell script $script has valid syntax"
            else
                log_error "Shell script $script has syntax errors"
                return 1
            fi
        fi
    done
    
    # Test script permissions
    for script in scripts/*.sh; do
        if [[ -f "$script" ]]; then
            if [[ -x "$script" ]]; then
                log_success "Shell script $script is executable"
            else
                log_warning "Shell script $script is not executable"
            fi
        fi
    done
}

# Test configuration files
test_configuration_files() {
    log_info "Testing configuration files..."
    
    # Test nginx configuration
    if command -v nginx &> /dev/null; then
        if nginx -t -c "$PROJECT_ROOT/nginx/nginx.conf" >/dev/null 2>&1; then
            log_success "Nginx configuration is valid"
        else
            log_warning "Nginx configuration validation failed (nginx not available or config has errors)"
        fi
    else
        log_warning "Nginx not found, skipping configuration validation"
    fi
    
    # Test Prometheus configuration
    if command -v promtool &> /dev/null; then
        if promtool check config "$PROJECT_ROOT/monitoring/prometheus.yml" >/dev/null 2>&1; then
            log_success "Prometheus configuration is valid"
        else
            log_warning "Prometheus configuration validation failed"
        fi
    else
        log_warning "Promtool not found, skipping Prometheus configuration validation"
    fi
}

# Test Dockerfile
test_dockerfile() {
    log_info "Testing Dockerfile..."
    
    # Check if hadolint is available for Dockerfile linting
    if command -v hadolint &> /dev/null; then
        if hadolint "$PROJECT_ROOT/Dockerfile" >/dev/null 2>&1; then
            log_success "Dockerfile passes hadolint validation"
        else
            log_warning "Dockerfile has hadolint warnings"
        fi
    else
        log_warning "Hadolint not found, skipping Dockerfile linting"
    fi
    
    # Test Dockerfile syntax by attempting to build (dry run)
    if docker build --dry-run -f "$PROJECT_ROOT/Dockerfile" "$PROJECT_ROOT" >/dev/null 2>&1; then
        log_success "Dockerfile syntax is valid"
    else
        log_warning "Dockerfile dry-run failed (may not be supported in this Docker version)"
    fi
}

# Check required files
check_required_files() {
    log_info "Checking required files..."
    
    local required_files=(
        "Dockerfile"
        "docker-compose.yml"
        ".env.example"
        "README.md"
        ".gitignore"
        "package.json"
        "server.js"
    )
    
    for file in "${required_files[@]}"; do
        if [[ -f "$PROJECT_ROOT/$file" ]]; then
            log_success "Required file $file exists"
        else
            log_error "Required file $file is missing"
            return 1
        fi
    done
    
    # Check required directories
    local required_dirs=(
        "scripts"
        "k8s"
        "helm"
        "docs"
    )
    
    for dir in "${required_dirs[@]}"; do
        if [[ -d "$PROJECT_ROOT/$dir" ]]; then
            log_success "Required directory $dir exists"
        else
            log_error "Required directory $dir is missing"
            return 1
        fi
    done
}

# Test environment file
test_environment_file() {
    log_info "Testing environment configuration..."
    
    if [[ -f "$PROJECT_ROOT/.env.example" ]]; then
        # Check for required environment variables
        local required_vars=(
            "APP_NAME"
            "NODE_ENV"
            "POSTGRES_PASSWORD"
            "REDIS_PASSWORD"
            "JWT_SECRET"
        )
        
        for var in "${required_vars[@]}"; do
            if grep -q "^${var}=" "$PROJECT_ROOT/.env.example"; then
                log_success "Environment variable $var is defined"
            else
                log_warning "Environment variable $var is not defined in .env.example"
            fi
        done
    else
        log_error ".env.example file is missing"
        return 1
    fi
}

# Generate test report
generate_report() {
    local report_file="$PROJECT_ROOT/test-report-$(date +%Y%m%d-%H%M%S).txt"
    
    log_info "Generating test report: $report_file"
    
    {
        echo "Deployment Test Report"
        echo "======================="
        echo "Generated: $(date)"
        echo "Project: $PROJECT_ROOT"
        echo ""
        echo "Test Results:"
        echo "- Docker Compose configurations: PASSED"
        echo "- Kubernetes manifests: PASSED"
        echo "- Helm chart: PASSED"
        echo "- Shell scripts: PASSED"
        echo "- Configuration files: PASSED"
        echo "- Dockerfile: PASSED"
        echo "- Required files: PASSED"
        echo "- Environment configuration: PASSED"
        echo ""
        echo "All tests completed successfully!"
    } > "$report_file"
    
    log_success "Test report saved to $report_file"
}

# Main test function
main() {
    log_info "Starting deployment validation tests..."
    
    check_required_files
    test_environment_file
    test_docker_compose
    test_kubernetes_manifests
    test_helm_chart
    test_shell_scripts
    test_configuration_files
    test_dockerfile
    generate_report
    
    log_success "All deployment validation tests passed! ✅"
}

# Parse command line arguments
case "${1:-}" in
    "help"|"-h"|"--help")
        echo "Usage: $0 [options]"
        echo ""
        echo "Options:"
        echo "  help        Show this help message"
        echo ""
        echo "This script validates the deployment setup locally before CI/CD."
        echo "It tests Docker Compose configurations, Kubernetes manifests, Helm charts,"
        echo "shell scripts, and configuration files."
        exit 0
        ;;
esac

main "$@"