#!/bin/bash

# Build and Push Script
# Usage: ./scripts/build-and-push.sh [tag] [registry]
# Example: ./scripts/build-and-push.sh v1.2.3 docker.io/yourorg

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
TAG="${1:-latest}"
REGISTRY="${2:-your-registry}"
APP_NAME="${APP_NAME:-app}"
IMAGE_NAME="${REGISTRY}/${APP_NAME}"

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
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    if ! docker info &> /dev/null; then
        log_error "Cannot connect to Docker daemon"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Validate tag format
validate_tag() {
    local tag="$1"
    
    if [[ -z "$tag" ]]; then
        log_error "Tag cannot be empty"
        exit 1
    fi
    
    # Basic validation for semver or git tag format
    if [[ ! "$tag" =~ ^[a-zA-Z0-9._-]+$ ]]; then
        log_error "Invalid tag format: $tag"
        log_error "Tag should contain only alphanumeric characters, dots, hyphens, and underscores"
        exit 1
    fi
    
    log_success "Tag validation passed: $tag"
}

# Build Docker image
build_image() {
    local tag="$1"
    
    log_info "Building Docker image: ${IMAGE_NAME}:${tag}"
    
    cd "$PROJECT_ROOT"
    
    # Build with buildkit for better performance and caching
    DOCKER_BUILDKIT=1 docker build \
        --tag "${IMAGE_NAME}:${tag}" \
        --tag "${IMAGE_NAME}:latest" \
        --build-arg BUILDKIT_INLINE_CACHE=1 \
        --cache-from "${IMAGE_NAME}:latest" \
        .
    
    log_success "Docker image built successfully"
}

# Run security scan on image
security_scan() {
    local tag="$1"
    
    log_info "Running security scan on ${IMAGE_NAME}:${tag}"
    
    # Check if trivy is installed
    if command -v trivy &> /dev/null; then
        trivy image --exit-code 1 --severity HIGH,CRITICAL "${IMAGE_NAME}:${tag}" || {
            log_warning "Security scan found vulnerabilities"
            log_info "Review the scan results above before proceeding"
            read -p "Continue anyway? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                log_error "Aborting due to security vulnerabilities"
                exit 1
            fi
        }
    else
        log_warning "Trivy not found, skipping security scan"
        log_info "Install Trivy for security scanning: https://github.com/aquasecurity/trivy"
    fi
    
    log_success "Security scan completed"
}

# Push Docker image
push_image() {
    local tag="$1"
    
    log_info "Pushing Docker image: ${IMAGE_NAME}:${tag}"
    
    docker push "${IMAGE_NAME}:${tag}"
    docker push "${IMAGE_NAME}:latest"
    
    log_success "Docker image pushed successfully"
}

# Generate image metadata
generate_metadata() {
    local tag="$1"
    
    log_info "Generating image metadata..."
    
    local image_id=$(docker inspect "${IMAGE_NAME}:${tag}" --format='{{.Id}}')
    local created_time=$(docker inspect "${IMAGE_NAME}:${tag}" --format='{{.Created}}')
    local size=$(docker images "${IMAGE_NAME}:${tag}" --format='{{.Size}}')
    
    local metadata_file="${PROJECT_ROOT}/build/metadata-${tag}.json"
    mkdir -p "${PROJECT_ROOT}/build"
    
    cat > "$metadata_file" << EOF
{
  "image": "${IMAGE_NAME}:${tag}",
  "image_id": "${image_id}",
  "tag": "${tag}",
  "created": "${created_time}",
  "size": "${size}",
  "build_time": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "git_commit": "$(git rev-parse HEAD 2>/dev/null || echo 'unknown')",
  "git_branch": "$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo 'unknown')",
  "git_tag": "$(git describe --tags --exact-match 2>/dev/null || echo 'none')"
}
EOF
    
    log_success "Image metadata saved to ${metadata_file}"
}

# Create multi-platform build
build_multi_platform() {
    local tag="$1"
    
    log_info "Building multi-platform image: ${IMAGE_NAME}:${tag}"
    
    cd "$PROJECT_ROOT"
    
    # Check if buildx is available
    if ! docker buildx version &> /dev/null; then
        log_warning "Docker buildx not available, skipping multi-platform build"
        return 0
    fi
    
    # Create buildx builder if it doesn't exist
    if ! docker buildx inspect multiplatform-builder &> /dev/null; then
        docker buildx create --name multiplatform-builder --use
    fi
    
    # Build for multiple platforms
    docker buildx build \
        --platform linux/amd64,linux/arm64 \
        --tag "${IMAGE_NAME}:${tag}" \
        --tag "${IMAGE_NAME}:latest" \
        --push \
        .
    
    log_success "Multi-platform image built and pushed"
}

# Update deployment files with new tag
update_deployment_files() {
    local tag="$1"
    
    log_info "Updating deployment files with new tag: ${tag}"
    
    # Update Kubernetes manifests
    if [[ -f "${PROJECT_ROOT}/k8s/deployment.yaml" ]]; then
        sed -i.bak "s|image: your-registry/app:.*|image: ${IMAGE_NAME}:${tag}|g" "${PROJECT_ROOT}/k8s/deployment.yaml"
        log_success "Updated k8s/deployment.yaml"
    fi
    
    # Update Helm values
    if [[ -f "${PROJECT_ROOT}/helm/values.yaml" ]]; then
        sed -i.bak "s|repository: your-registry/app|repository: ${REGISTRY}/${APP_NAME}|g" "${PROJECT_ROOT}/helm/values.yaml"
        sed -i.bak "s|tag: \"latest\"|tag: \"${tag}\"|g" "${PROJECT_ROOT}/helm/values.yaml"
        log_success "Updated helm/values.yaml"
    fi
    
    # Update Docker Compose
    if [[ -f "${PROJECT_ROOT}/docker-compose.yml" ]]; then
        sed -i.bak "s|image: \${APP_NAME:-app}:\${TAG:-latest}|image: ${IMAGE_NAME}:${tag}|g" "${PROJECT_ROOT}/docker-compose.yml"
        log_success "Updated docker-compose.yml"
    fi
    
    log_success "All deployment files updated"
}

# Cleanup old images
cleanup_old_images() {
    log_info "Cleaning up old Docker images..."
    
    # Remove dangling images
    docker image prune -f
    
    # Remove old versions of our image (keep last 5)
    local old_images=$(docker images "${IMAGE_NAME}" --format "table {{.Repository}}:{{.Tag}}" | grep -v "latest" | tail -n +6 || true)
    
    if [[ -n "$old_images" ]]; then
        echo "$old_images" | xargs -r docker rmi || true
        log_success "Cleaned up old images"
    else
        log_info "No old images to clean up"
    fi
}

# Main build and push function
main() {
    local tag="$TAG"
    local registry="$REGISTRY"
    
    log_info "Starting build and push process for ${APP_NAME}:${tag}"
    
    check_prerequisites
    validate_tag "$tag"
    
    # Build image
    build_image "$tag"
    
    # Security scan
    security_scan "$tag"
    
    # Push image
    push_image "$tag"
    
    # Generate metadata
    generate_metadata "$tag"
    
    # Optional: Multi-platform build
    if [[ "${MULTI_PLATFORM:-false}" == "true" ]]; then
        build_multi_platform "$tag"
    fi
    
    # Update deployment files
    update_deployment_files "$tag"
    
    # Cleanup
    cleanup_old_images
    
    log_success "Build and push process completed successfully!"
    log_info "Image: ${IMAGE_NAME}:${tag}"
    log_info "Metadata: ${PROJECT_ROOT}/build/metadata-${tag}.json"
}

# Parse command line arguments
case "${1:-}" in
    "help"|"-h"|"--help")
        echo "Usage: $0 [tag] [registry] [options]"
        echo ""
        echo "Arguments:"
        echo "  tag        Image tag (default: latest)"
        echo "  registry   Container registry (default: your-registry)"
        echo ""
        echo "Environment Variables:"
        echo "  APP_NAME           Application name (default: app)"
        echo "  MULTI_PLATFORM     Enable multi-platform build (default: false)"
        echo ""
        echo "Examples:"
        echo "  $0 v1.2.3 docker.io/yourorg"
        echo "  $0 latest my-registry.com/company"
        echo "  MULTI_PLATFORM=true $0 v1.2.3"
        exit 0
        ;;
esac

main "$@"