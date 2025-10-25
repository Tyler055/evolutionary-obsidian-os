#!/bin/bash

# ObsidianOS Health Check Script
# Comprehensive system health validation

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
TOTAL_CHECKS=0
PASSED_CHECKS=0
FAILED_CHECKS=0
WARNING_CHECKS=0

# Logging functions
log() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

success() {
    echo -e "${GREEN}[PASS]${NC} $1"
    ((PASSED_CHECKS++))
}

error() {
    echo -e "${RED}[FAIL]${NC} $1"
    ((FAILED_CHECKS++))
}

warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
    ((WARNING_CHECKS++))
}

check() {
    ((TOTAL_CHECKS++))
}

# Check if ObsidianOS is installed
check_installation() {
    log "Checking ObsidianOS installation..."
    check
    
    if python3 -c "import obsidian_os" 2>/dev/null; then
        success "ObsidianOS package is installed"
    else
        error "ObsidianOS package not found"
        return 1
    fi
}

# Check directory structure
check_directories() {
    log "Checking directory structure..."
    
    local dirs=(
        "$HOME/.obsidian_os"
        "$HOME/.obsidian_os/config"
        "$HOME/.obsidian_os/data"
        "$HOME/.obsidian_os/logs"
        "$HOME/.obsidian_os/cache"
        "$HOME/.obsidian_os/backups"
        "$HOME/.obsidian_os/keys"
    )
    
    for dir in "${dirs[@]}"; do
        check
        if [ -d "$dir" ]; then
            success "Directory exists: $dir"
        else
            error "Missing directory: $dir"
        fi
    done
}

# Check configuration files
check_configuration() {
    log "Checking configuration files..."
    
    local configs=(
        "$HOME/.obsidian_os/config/system.yaml"
        "$HOME/.obsidian_os/config/components.yaml"
        "$HOME/.obsidian_os/config/network.yaml"
        "$HOME/.obsidian_os/config/security.yaml"
        "$HOME/.obsidian_os/config/performance.yaml"
    )
    
    for config in "${configs[@]}"; do
        check
        if [ -f "$config" ]; then
            success "Configuration file exists: $(basename $config)"
            
            # Check file permissions
            check
            local perms=$(stat -c "%a" "$config" 2>/dev/null || stat -f "%A" "$config" 2>/dev/null)
            if [ "$perms" = "600" ]; then
                success "Correct permissions on $(basename $config)"
            else
                warning "Incorrect permissions on $(basename $config): $perms (should be 600)"
            fi
        else
            error "Missing configuration file: $(basename $config)"
        fi
    done
}

# Check cryptographic keys
check_keys() {
    log "Checking cryptographic keys..."
    
    check
    if [ -d "$HOME/.obsidian_os/keys" ]; then
        local key_count=$(find "$HOME/.obsidian_os/keys" -name "*.key" -o -name "*.pem" | wc -l)
        if [ "$key_count" -gt 0 ]; then
            success "Cryptographic keys found ($key_count files)"
        else
            error "No cryptographic keys found"
        fi
        
        # Check key permissions
        check
        local bad_perms=$(find "$HOME/.obsidian_os/keys" -type f ! -perm 600 | wc -l)
        if [ "$bad_perms" -eq 0 ]; then
            success "All key files have correct permissions"
        else
            error "$bad_perms key files have incorrect permissions"
        fi
    else
        error "Keys directory not found"
    fi
}

# Check system resources
check_resources() {
    log "Checking system resources..."
    
    # Check memory
    check
    local total_mem=$(free -m | awk 'NR==2{print $2}')
    if [ "$total_mem" -ge 16384 ]; then
        success "Sufficient memory: ${total_mem}MB"
    elif [ "$total_mem" -ge 8192 ]; then
        warning "Limited memory: ${total_mem}MB (16GB recommended)"
    else
        error "Insufficient memory: ${total_mem}MB (minimum 8GB required)"
    fi
    
    # Check disk space
    check
    local available_space=$(df "$HOME" | tail -1 | awk '{print $4}')
    local available_gb=$((available_space / 1024 / 1024))
    if [ "$available_gb" -ge 100 ]; then
        success "Sufficient disk space: ${available_gb}GB"
    elif [ "$available_gb" -ge 50 ]; then
        warning "Limited disk space: ${available_gb}GB (100GB recommended)"
    else
        error "Insufficient disk space: ${available_gb}GB (minimum 50GB required)"
    fi
    
    # Check CPU cores
    check
    local cpu_cores=$(nproc)
    if [ "$cpu_cores" -ge 8 ]; then
        success "Sufficient CPU cores: $cpu_cores"
    elif [ "$cpu_cores" -ge 4 ]; then
        warning "Limited CPU cores: $cpu_cores (8+ recommended)"
    else
        error "Insufficient CPU cores: $cpu_cores (minimum 4 required)"
    fi
}

# Check Python dependencies
check_dependencies() {
    log "Checking Python dependencies..."
    
    local deps=(
        "numpy"
        "cryptography"
        "pyyaml"
        "asyncio"
    )
    
    for dep in "${deps[@]}"; do
        check
        if python3 -c "import $dep" 2>/dev/null; then
            success "Python dependency available: $dep"
        else
            error "Missing Python dependency: $dep"
        fi
    done
}

# Check network connectivity
check_network() {
    log "Checking network connectivity..."
    
    check
    if ping -c 1 8.8.8.8 >/dev/null 2>&1; then
        success "Internet connectivity available"
    else
        warning "No internet connectivity (may affect some features)"
    fi
    
    # Check if ports are available
    local ports=(8080 9090)
    for port in "${ports[@]}"; do
        check
        if ! netstat -tuln 2>/dev/null | grep ":$port " >/dev/null; then
            success "Port $port is available"
        else
            warning "Port $port is in use"
        fi
    done
}

# Check ObsidianOS components
check_components() {
    log "Checking ObsidianOS components..."
    
    # Try to import core modules
    local modules=(
        "obsidian_os.core"
        "obsidian_os.components"
        "obsidian_os.security"
        "obsidian_os.interfaces"
        "obsidian_os.utils"
    )
    
    for module in "${modules[@]}"; do
        check
        if python3 -c "import $module" 2>/dev/null; then
            success "Module available: $module"
        else
            error "Module not available: $module"
        fi
    done
}

# Check system processes
check_processes() {
    log "Checking system processes..."
    
    check
    if pgrep -f "obsidian_os" >/dev/null; then
        success "ObsidianOS processes are running"
        
        # Show process details
        local process_count=$(pgrep -f "obsidian_os" | wc -l)
        log "Found $process_count ObsidianOS processes"
    else
        warning "No ObsidianOS processes found (system may not be running)"
    fi
}

# Check log files
check_logs() {
    log "Checking log files..."
    
    check
    if [ -d "$HOME/.obsidian_os/logs" ]; then
        local log_count=$(find "$HOME/.obsidian_os/logs" -name "*.log" | wc -l)
        if [ "$log_count" -gt 0 ]; then
            success "Log files found ($log_count files)"
            
            # Check for recent activity
            check
            local recent_logs=$(find "$HOME/.obsidian_os/logs" -name "*.log" -mtime -1 | wc -l)
            if [ "$recent_logs" -gt 0 ]; then
                success "Recent log activity detected"
            else
                warning "No recent log activity (system may not be active)"
            fi
        else
            warning "No log files found"
        fi
    else
        error "Logs directory not found"
    fi
}

# Check security status
check_security() {
    log "Checking security status..."
    
    # Check file permissions on sensitive directories
    check
    local obsidian_perms=$(stat -c "%a" "$HOME/.obsidian_os" 2>/dev/null || stat -f "%A" "$HOME/.obsidian_os" 2>/dev/null)
    if [ "$obsidian_perms" = "700" ]; then
        success "Correct permissions on ObsidianOS directory"
    else
        error "Incorrect permissions on ObsidianOS directory: $obsidian_perms (should be 700)"
    fi
    
    # Check if running as root (should not be)
    check
    if [ "$EUID" -eq 0 ]; then
        error "Running as root (security risk)"
    else
        success "Not running as root"
    fi
}

# Performance check
check_performance() {
    log "Checking performance indicators..."
    
    # Check system load
    check
    local load_avg=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | sed 's/,//')
    local cpu_cores=$(nproc)
    local load_per_core=$(echo "scale=2; $load_avg / $cpu_cores" | bc -l 2>/dev/null || echo "0")
    
    if (( $(echo "$load_per_core < 0.7" | bc -l 2>/dev/null || echo "1") )); then
        success "System load is normal: $load_avg (${load_per_core} per core)"
    elif (( $(echo "$load_per_core < 1.0" | bc -l 2>/dev/null || echo "0") )); then
        warning "System load is moderate: $load_avg (${load_per_core} per core)"
    else
        error "System load is high: $load_avg (${load_per_core} per core)"
    fi
    
    # Check memory usage
    check
    local mem_usage=$(free | awk 'NR==2{printf "%.1f", $3*100/$2}')
    if (( $(echo "$mem_usage < 80" | bc -l 2>/dev/null || echo "1") )); then
        success "Memory usage is normal: ${mem_usage}%"
    elif (( $(echo "$mem_usage < 90" | bc -l 2>/dev/null || echo "0") )); then
        warning "Memory usage is high: ${mem_usage}%"
    else
        error "Memory usage is critical: ${mem_usage}%"
    fi
}

# Generate summary report
generate_summary() {
    echo
    echo "=========================================="
    echo "         Health Check Summary"
    echo "=========================================="
    echo
    echo "Total Checks: $TOTAL_CHECKS"
    echo -e "Passed: ${GREEN}$PASSED_CHECKS${NC}"
    echo -e "Warnings: ${YELLOW}$WARNING_CHECKS${NC}"
    echo -e "Failed: ${RED}$FAILED_CHECKS${NC}"
    echo
    
    local success_rate=$((PASSED_CHECKS * 100 / TOTAL_CHECKS))
    
    if [ "$FAILED_CHECKS" -eq 0 ]; then
        if [ "$WARNING_CHECKS" -eq 0 ]; then
            echo -e "${GREEN}✓ System is healthy and ready for operation${NC}"
        else
            echo -e "${YELLOW}⚠ System is operational with minor issues${NC}"
        fi
    else
        echo -e "${RED}✗ System has critical issues that need attention${NC}"
    fi
    
    echo "Success Rate: ${success_rate}%"
    echo
    
    if [ "$FAILED_CHECKS" -gt 0 ]; then
        echo "Please review the failed checks above and consult:"
        echo "- Installation guide: docs/deployment/INSTALLATION.md"
        echo "- Troubleshooting guide: docs/deployment/TROUBLESHOOTING.md"
        echo
        return 1
    fi
    
    return 0
}

# Main function
main() {
    echo "=========================================="
    echo "       ObsidianOS Health Check"
    echo "=========================================="
    echo
    
    check_installation
    check_directories
    check_configuration
    check_keys
    check_resources
    check_dependencies
    check_network
    check_components
    check_processes
    check_logs
    check_security
    check_performance
    
    generate_summary
}

# Run main function
main "$@"