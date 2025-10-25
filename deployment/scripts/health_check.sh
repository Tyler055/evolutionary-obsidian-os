#!/bin/bash
# Health check script for ObsidianOS
# Usage: ./health_check.sh [--comprehensive] [--component <name>] [--timeout <seconds>]

set -euo pipefail

# Default values
COMPREHENSIVE=false
COMPONENT=""
TIMEOUT=30
INSTALL_DIR="/opt/obsidian-os"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --comprehensive)
            COMPREHENSIVE=true
            shift
            ;;
        --component)
            COMPONENT="$2"
            shift 2
            ;;
        --timeout)
            TIMEOUT="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo "Options:"
            echo "  --comprehensive    Run comprehensive health checks"
            echo "  --component NAME   Check specific component only"
            echo "  --timeout SECONDS  Timeout for checks (default: 30)"
            echo "  --help            Show this help"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

log() {
    echo -e "${BLUE}[$(date +'%H:%M:%S')]${NC} $1"
}

success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[⚠]${NC} $1"
}

error() {
    echo -e "${RED}[✗]${NC} $1"
}

# Check if ObsidianOS is running
check_service_status() {
    log "Checking service status..."
    
    if systemctl is-active --quiet obsidian-os; then
        success "ObsidianOS service is running"
        return 0
    else
        error "ObsidianOS service is not running"
        return 1
    fi
}

# Check system resources
check_system_resources() {
    log "Checking system resources..."
    
    # Check memory usage
    MEMORY_USAGE=$(free | awk 'NR==2{printf "%.1f", $3*100/$2}')
    if (( $(echo "$MEMORY_USAGE > 90" | bc -l) )); then
        warning "High memory usage: ${MEMORY_USAGE}%"
    else
        success "Memory usage: ${MEMORY_USAGE}%"
    fi
    
    # Check disk usage
    DISK_USAGE=$(df "$INSTALL_DIR" | awk 'NR==2{print $5}' | sed 's/%//')
    if [[ $DISK_USAGE -gt 90 ]]; then
        warning "High disk usage: ${DISK_USAGE}%"
    else
        success "Disk usage: ${DISK_USAGE}%"
    fi
    
    # Check CPU load
    CPU_LOAD=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | sed 's/,//')
    CPU_CORES=$(nproc)
    if (( $(echo "$CPU_LOAD > $CPU_CORES" | bc -l) )); then
        warning "High CPU load: $CPU_LOAD (cores: $CPU_CORES)"
    else
        success "CPU load: $CPU_LOAD (cores: $CPU_CORES)"
    fi
}

# Check network connectivity
check_network() {
    log "Checking network connectivity..."
    
    # Check if ports are listening
    PORTS=(8080 8443 9090)
    for port in "${PORTS[@]}"; do
        if netstat -tuln | grep -q ":$port "; then
            success "Port $port is listening"
        else
            warning "Port $port is not listening"
        fi
    done
    
    # Check HTTP endpoints
    if curl -f -s -m 5 http://localhost:8080/health >/dev/null 2>&1; then
        success "Persona interface is responding"
    else
        error "Persona interface is not responding"
    fi
    
    if curl -f -s -m 5 http://localhost:8443/health >/dev/null 2>&1; then
        success "Admin interface is responding"
    else
        error "Admin interface is not responding"
    fi
}

# Check database connectivity
check_database() {
    log "Checking database connectivity..."
    
    if sudo -u obsidian psql -h localhost -U obsidian -d obsidian_os -c "SELECT 1;" >/dev/null 2>&1; then
        success "Database connection successful"
    else
        error "Database connection failed"
        return 1
    fi
}

# Check AI components
check_ai_components() {
    log "Checking AI components..."
    
    cd "$INSTALL_DIR/src"
    source ../venv/bin/activate
    
    if [[ -n "$COMPONENT" ]]; then
        # Check specific component
        if python -m obsidian_os.utils.component_health --component "$COMPONENT" --timeout "$TIMEOUT"; then
            success "Component $COMPONENT is healthy"
        else
            error "Component $COMPONENT is unhealthy"
            return 1
        fi
    else
        # Check all components
        COMPONENTS=(super_ai_alpha super_ai_omega bridger sentinel interpreter architect warden chronicler umbra)
        for component in "${COMPONENTS[@]}"; do
            if python -m obsidian_os.utils.component_health --component "$component" --timeout 10; then
                success "Component $component is healthy"
            else
                warning "Component $component is unhealthy"
            fi
        done
    fi
}

# Check consensus status
check_consensus() {
    log "Checking consensus status..."
    
    cd "$INSTALL_DIR/src"
    source ../venv/bin/activate
    
    if python -m obsidian_os.security.consensus_status --timeout "$TIMEOUT"; then
        success "Consensus is healthy"
    else
        error "Consensus issues detected"
        return 1
    fi
}

# Check performance metrics
check_performance() {
    log "Checking performance metrics..."
    
    cd "$INSTALL_DIR/src"
    source ../venv/bin/activate
    
    # Check response times
    RESPONSE_TIME=$(python -m obsidian_os.monitoring.get_metric --metric response_time_p95)
    if (( $(echo "$RESPONSE_TIME > 1000" | bc -l) )); then
        warning "High response time: ${RESPONSE_TIME}ms"
    else
        success "Response time: ${RESPONSE_TIME}ms"
    fi
    
    # Check error rate
    ERROR_RATE=$(python -m obsidian_os.monitoring.get_metric --metric error_rate)
    if (( $(echo "$ERROR_RATE > 0.01" | bc -l) )); then
        warning "High error rate: ${ERROR_RATE}%"
    else
        success "Error rate: ${ERROR_RATE}%"
    fi
}

# Check security status
check_security() {
    log "Checking security status..."
    
    cd "$INSTALL_DIR/src"
    source ../venv/bin/activate
    
    # Check for tainted components
    TAINTED_COUNT=$(python -m obsidian_os.security.taint_status --count-only)
    if [[ $TAINTED_COUNT -gt 0 ]]; then
        error "$TAINTED_COUNT tainted components detected"
        return 1
    else
        success "No tainted components detected"
    fi
    
    # Check integrity
    if python -m obsidian_os.security.integrity_check --quick; then
        success "System integrity verified"
    else
        error "System integrity check failed"
        return 1
    fi
}

# Main health check function
main() {
    echo "=== ObsidianOS Health Check ==="
    echo "Timestamp: $(date)"
    echo "Comprehensive: $COMPREHENSIVE"
    echo "Component: ${COMPONENT:-all}"
    echo "Timeout: ${TIMEOUT}s"
    echo ""
    
    EXIT_CODE=0
    
    # Basic checks
    check_service_status || EXIT_CODE=1
    check_system_resources
    check_network || EXIT_CODE=1
    check_database || EXIT_CODE=1
    
    # AI system checks
    if [[ "$COMPREHENSIVE" == "true" ]]; then
        check_ai_components || EXIT_CODE=1
        check_consensus || EXIT_CODE=1
        check_performance
        check_security || EXIT_CODE=1
    fi
    
    echo ""
    if [[ $EXIT_CODE -eq 0 ]]; then
        success "=== Health Check PASSED ==="
    else
        error "=== Health Check FAILED ==="
    fi
    
    exit $EXIT_CODE
}

# Run main function
main "$@"