#!/bin/bash
# Backup script for ObsidianOS
# Usage: ./backup.sh [--type full|incremental|config] [--output-dir DIR] [--compress] [--encrypt]

set -euo pipefail

# Default values
BACKUP_TYPE="incremental"
OUTPUT_DIR="/opt/obsidian-os/backups"
INSTALL_DIR="/opt/obsidian-os"
COMPRESS=true
ENCRYPT=true
RETENTION_DAYS=30

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --type)
            BACKUP_TYPE="$2"
            shift 2
            ;;
        --output-dir)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --no-compress)
            COMPRESS=false
            shift
            ;;
        --no-encrypt)
            ENCRYPT=false
            shift
            ;;
        --retention-days)
            RETENTION_DAYS="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo "Options:"
            echo "  --type TYPE           Backup type (full|incremental|config)"
            echo "  --output-dir DIR      Output directory for backups"
            echo "  --no-compress         Disable compression"
            echo "  --no-encrypt          Disable encryption"
            echo "  --retention-days N    Keep backups for N days"
            echo "  --help               Show this help"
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

# Create backup directory structure
setup_backup_dir() {
    local backup_date=$(date +%Y%m%d_%H%M%S)
    local backup_dir="$OUTPUT_DIR/$backup_date"
    
    mkdir -p "$backup_dir"
    echo "$backup_dir"
}

# Backup configuration files
backup_config() {
    local backup_dir="$1"
    log "Backing up configuration..."
    
    local config_backup="$backup_dir/config"
    mkdir -p "$config_backup"
    
    # Copy configuration files
    cp -r "$INSTALL_DIR/config"/* "$config_backup/" 2>/dev/null || true
    
    # Copy environment file (excluding sensitive data)
    if [[ -f "$INSTALL_DIR/.env" ]]; then
        grep -v "PASSWORD\|SECRET\|KEY" "$INSTALL_DIR/.env" > "$config_backup/env_template" || true
    fi
    
    # Create archive if compression enabled
    if [[ "$COMPRESS" == "true" ]]; then
        tar -czf "$backup_dir/config.tar.gz" -C "$backup_dir" config
        rm -rf "$config_backup"
    fi
    
    success "Configuration backup completed"
}

# Backup database
backup_database() {
    local backup_dir="$1"
    log "Backing up database..."
    
    local db_backup="$backup_dir/database.sql"
    
    # Create database dump
    if sudo -u obsidian pg_dump obsidian_os > "$db_backup"; then
        success "Database backup completed"
        
        # Compress if enabled
        if [[ "$COMPRESS" == "true" ]]; then
            gzip "$db_backup"
        fi
    else
        error "Database backup failed"
        return 1
    fi
}

# Backup AI models
backup_models() {
    local backup_dir="$1"
    log "Backing up AI models..."
    
    if [[ -d "$INSTALL_DIR/models" ]]; then
        local models_backup="$backup_dir/models"
        
        if [[ "$COMPRESS" == "true" ]]; then
            tar -czf "$backup_dir/models.tar.gz" -C "$INSTALL_DIR" models
        else
            cp -r "$INSTALL_DIR/models" "$models_backup"
        fi
        
        success "Models backup completed"
    else
        warning "Models directory not found, skipping"
    fi
}

# Backup system state
backup_system_state() {
    local backup_dir="$1"
    log "Backing up system state..."
    
    cd "$INSTALL_DIR/src"
    source ../venv/bin/activate
    
    # Create system state snapshot
    if python -m obsidian_os.utils.state_backup --output "$backup_dir/system_state.json"; then
        success "System state backup completed"
        
        # Compress if enabled
        if [[ "$COMPRESS" == "true" ]]; then
            gzip "$backup_dir/system_state.json"
        fi
    else
        error "System state backup failed"
        return 1
    fi
}

# Create golden image snapshot
backup_golden_image() {
    local backup_dir="$1"
    log "Creating golden image snapshot..."
    
    cd "$INSTALL_DIR/src"
    source ../venv/bin/activate
    
    # Create golden image
    if python -m obsidian_os.recovery.create_golden_snapshot --output "$backup_dir/golden_image.snapshot"; then
        success "Golden image snapshot created"
        
        # Compress if enabled
        if [[ "$COMPRESS" == "true" ]]; then
            gzip "$backup_dir/golden_image.snapshot"
        fi
    else
        error "Golden image creation failed"
        return 1
    fi
}

# Backup logs
backup_logs() {
    local backup_dir="$1"
    log "Backing up logs..."
    
    if [[ -d "$INSTALL_DIR/logs" ]]; then
        local logs_backup="$backup_dir/logs"
        
        # Only backup logs from last 7 days to save space
        find "$INSTALL_DIR/logs" -name "*.log" -mtime -7 -exec cp {} "$logs_backup/" \; 2>/dev/null || true
        
        if [[ "$COMPRESS" == "true" ]]; then
            tar -czf "$backup_dir/logs.tar.gz" -C "$backup_dir" logs
            rm -rf "$logs_backup"
        fi
        
        success "Logs backup completed"
    else
        warning "Logs directory not found, skipping"
    fi
}

# Encrypt backup if enabled
encrypt_backup() {
    local backup_dir="$1"
    
    if [[ "$ENCRYPT" == "true" ]]; then
        log "Encrypting backup..."
        
        # Create encrypted archive
        local encrypted_file="$backup_dir.tar.gz.enc"
        
        # Create tar archive
        tar -czf "$backup_dir.tar.gz" -C "$(dirname "$backup_dir")" "$(basename "$backup_dir")"
        
        # Encrypt with GPG (assumes GPG key is configured)
        if command -v gpg &> /dev/null; then
            gpg --cipher-algo AES256 --compress-algo 1 --s2k-mode 3 \
                --s2k-digest-algo SHA512 --s2k-count 65536 \
                --symmetric --output "$encrypted_file" "$backup_dir.tar.gz"
            
            # Remove unencrypted files
            rm -rf "$backup_dir" "$backup_dir.tar.gz"
            
            success "Backup encrypted: $(basename "$encrypted_file")"
        else
            warning "GPG not available, backup not encrypted"
        fi
    fi
}

# Cleanup old backups
cleanup_old_backups() {
    log "Cleaning up old backups..."
    
    # Remove backups older than retention period
    find "$OUTPUT_DIR" -type f -name "*.tar.gz*" -mtime +$RETENTION_DAYS -delete 2>/dev/null || true
    find "$OUTPUT_DIR" -type d -mtime +$RETENTION_DAYS -exec rm -rf {} \; 2>/dev/null || true
    
    success "Old backups cleaned up (retention: $RETENTION_DAYS days)"
}

# Get last backup timestamp for incremental backups
get_last_backup_time() {
    local last_backup=$(find "$OUTPUT_DIR" -name "*.tar.gz*" -o -type d | sort | tail -1)
    if [[ -n "$last_backup" ]]; then
        stat -c %Y "$last_backup" 2>/dev/null || echo "0"
    else
        echo "0"
    fi
}

# Perform full backup
full_backup() {
    local backup_dir="$1"
    
    log "Performing full backup..."
    
    backup_config "$backup_dir"
    backup_database "$backup_dir"
    backup_models "$backup_dir"
    backup_system_state "$backup_dir"
    backup_golden_image "$backup_dir"
    backup_logs "$backup_dir"
    
    success "Full backup completed"
}

# Perform incremental backup
incremental_backup() {
    local backup_dir="$1"
    local last_backup_time=$(get_last_backup_time)
    
    log "Performing incremental backup (since $(date -d @$last_backup_time))..."
    
    # Always backup config and database for incremental
    backup_config "$backup_dir"
    backup_database "$backup_dir"
    backup_system_state "$backup_dir"
    
    # Only backup models if they've changed
    if [[ -d "$INSTALL_DIR/models" ]]; then
        local models_changed=$(find "$INSTALL_DIR/models" -newer "@$last_backup_time" | wc -l)
        if [[ $models_changed -gt 0 ]]; then
            backup_models "$backup_dir"
        else
            log "Models unchanged, skipping"
        fi
    fi
    
    # Backup recent logs only
    backup_logs "$backup_dir"
    
    success "Incremental backup completed"
}

# Perform config-only backup
config_backup() {
    local backup_dir="$1"
    
    log "Performing configuration backup..."
    
    backup_config "$backup_dir"
    
    success "Configuration backup completed"
}

# Create backup manifest
create_manifest() {
    local backup_dir="$1"
    local manifest_file="$backup_dir/MANIFEST"
    
    cat > "$manifest_file" << EOF
ObsidianOS Backup Manifest
=========================
Backup Type: $BACKUP_TYPE
Timestamp: $(date -Iseconds)
Hostname: $(hostname)
ObsidianOS Version: $(cd "$INSTALL_DIR/src" && python -c "import obsidian_os; print(obsidian_os.__version__)" 2>/dev/null || echo "unknown")
Compressed: $COMPRESS
Encrypted: $ENCRYPT

Contents:
EOF
    
    # List backup contents
    find "$backup_dir" -type f -exec basename {} \; | sort >> "$manifest_file"
    
    success "Backup manifest created"
}

# Main backup function
main() {
    echo "=== ObsidianOS Backup ==="
    echo "Type: $BACKUP_TYPE"
    echo "Output: $OUTPUT_DIR"
    echo "Compress: $COMPRESS"
    echo "Encrypt: $ENCRYPT"
    echo "Timestamp: $(date)"
    echo ""
    
    # Check if ObsidianOS is running
    if ! systemctl is-active --quiet obsidian-os; then
        warning "ObsidianOS service is not running"
    fi
    
    # Create backup directory
    local backup_dir=$(setup_backup_dir)
    log "Backup directory: $backup_dir"
    
    # Perform backup based on type
    case "$BACKUP_TYPE" in
        "full")
            full_backup "$backup_dir"
            ;;
        "incremental")
            incremental_backup "$backup_dir"
            ;;
        "config")
            config_backup "$backup_dir"
            ;;
        *)
            error "Unknown backup type: $BACKUP_TYPE"
            exit 1
            ;;
    esac
    
    # Create manifest
    create_manifest "$backup_dir"
    
    # Encrypt if enabled
    encrypt_backup "$backup_dir"
    
    # Cleanup old backups
    cleanup_old_backups
    
    success "=== Backup Completed Successfully ==="
    
    # Show backup size
    if [[ -d "$backup_dir" ]]; then
        local backup_size=$(du -sh "$backup_dir" | cut -f1)
        log "Backup size: $backup_size"
    elif [[ -f "$backup_dir.tar.gz.enc" ]]; then
        local backup_size=$(du -sh "$backup_dir.tar.gz.enc" | cut -f1)
        log "Encrypted backup size: $backup_size"
    fi
}

# Run main function
main "$@"