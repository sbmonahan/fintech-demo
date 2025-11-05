#!/bin/bash
# FinTech Demo Management Script
# Usage: ./manage.sh [command] [options]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default configuration
COMPOSE_FILE="docker-compose.yml"
PROJECT_NAME="fintech-demo"

# Helper functions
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

# Check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        log_error "Docker is not running. Please start Docker first."
        exit 1
    fi
}

# Build all services
build_services() {
    log_info "Building all services..."
    docker-compose -p $PROJECT_NAME build
    log_success "All services built successfully!"
}

# Start core API services only
start_apis() {
    log_info "Starting core API services..."
    docker-compose -p $PROJECT_NAME up -d accounts-api transactions-api payments-api cards-api loans-api
    log_success "Core API services started!"
}

# Start all services including consumers
start_all() {
    log_info "Starting all services..."
    docker-compose -p $PROJECT_NAME --profile consumers up -d
    log_success "All services started!"
}

# Start services in development mode
start_dev() {
    log_info "Starting services in development mode..."
    docker-compose -f docker-compose.yml -f docker-compose.dev.yml -p $PROJECT_NAME up -d
    log_success "Development environment started!"
}

# Start services in production mode
start_prod() {
    log_info "Starting services in production mode..."
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml -p $PROJECT_NAME up -d
    log_success "Production environment started!"
}

# Stop all services
stop_services() {
    log_info "Stopping all services..."
    docker-compose -p $PROJECT_NAME down
    log_success "All services stopped!"
}

# Check health of all services
check_health() {
    log_info "Checking service health..."
    
    services=("accounts-api:7400" "transactions-api:7401" "payments-api:7402" "cards-api:7403" "loans-api:7404")
    
    for service in "${services[@]}"; do
        name=${service%%:*}
        port=${service##*:}
        
        if curl -f -s "http://localhost:$port/health" > /dev/null; then
            log_success "$name is healthy"
        else
            log_error "$name is not responding"
        fi
    done
}

# Show logs for all or specific service
show_logs() {
    if [ -z "$2" ]; then
        log_info "Showing logs for all services..."
        docker-compose -p $PROJECT_NAME logs -f
    else
        log_info "Showing logs for $2..."
        docker-compose -p $PROJECT_NAME logs -f $2
    fi
}

# Clean up everything
cleanup() {
    log_warning "This will remove all containers, networks, and volumes. Are you sure? (y/N)"
    read -r response
    if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
        log_info "Cleaning up..."
        docker-compose -p $PROJECT_NAME down -v --remove-orphans
        docker system prune -f
        log_success "Cleanup completed!"
    else
        log_info "Cleanup cancelled."
    fi
}

# Show service status
show_status() {
    log_info "Service Status:"
    docker-compose -p $PROJECT_NAME ps
}

# Main script logic
case "$1" in
    "build")
        check_docker
        build_services
        ;;
    "start-apis")
        check_docker
        start_apis
        ;;
    "start-all")
        check_docker
        start_all
        ;;
    "dev")
        check_docker
        start_dev
        ;;
    "prod")
        check_docker
        start_prod
        ;;
    "stop")
        check_docker
        stop_services
        ;;
    "health")
        check_health
        ;;
    "logs")
        show_logs "$@"
        ;;
    "status")
        show_status
        ;;
    "cleanup")
        check_docker
        cleanup
        ;;
    "restart")
        check_docker
        stop_services
        sleep 2
        start_apis
        ;;
    *)
        echo "FinTech Demo Management Script"
        echo ""
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  build        Build all service images"
        echo "  start-apis   Start core API services only"
        echo "  start-all    Start all services including consumers"
        echo "  dev          Start in development mode with hot reload"
        echo "  prod         Start in production mode"
        echo "  stop         Stop all services"
        echo "  restart      Restart core API services"
        echo "  health       Check health of all services"
        echo "  logs [svc]   Show logs (optionally for specific service)"
        echo "  status       Show current service status"
        echo "  cleanup      Remove all containers, networks, and volumes"
        echo ""
        echo "Examples:"
        echo "  $0 build"
        echo "  $0 start-apis"
        echo "  $0 dev"
        echo "  $0 logs accounts-api"
        echo "  $0 health"
        ;;
esac