#!/bin/bash

# ObsidianOS Backup Script
# Creates comprehensive backups of system state, configuration, and data

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BACKUP_DIR="$HOME/.obsidian_os/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_NAME="obsidian_backup_$TIMESTAMP"
FULL_BACKUP_PATH="$BACKUP_DIR/$BACKUP_NAME"

# Logging functions
log() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Show usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo
    echo "Options:"
    echo "  -f, --full          Create full backup (default)"
    echo "  -c, --config-only   Backup configuration files only"
    echo "  -d, --data-only     Backup data files only"
    echo "  -k, --keys-only     Backup cryptographic keys only"
    echo "  -o, --output DIR    Specify backup output directory"
    echo "  -n, --name NAME     Specify backup name"
    echo "  -z, --compress      Compress backup (default: enabled)"
    echo "  --no-compress       Disable compression"
    echo "  -e, --encrypt       Encrypt backup"
    echo "  -v, --verify        Verify backup after creation"
    echo "  -h, --help          Show this help message"
    echo
    echo "Examples:"
    echo "  $0                           # Full backup with default settings"
    echo "  $0 --config-only             # Backup only configuration files"
    echo "  $0 --encrypt --verify        # Create encrypted backup and verify"
    echo "  $0 -o /external/backup       # Backup to external directory"
}

# Parse command line arguments
BACKUP_TYPE="full"
COMPRESS=true
ENCRYPT=false
VERIFY=false
CUSTOM_OUTPUT=""
CUSTOM_NAME=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -f|--full)
            BACKUP_TYPE="full"
            shift
            ;;
        -c|--config-only)
            BACKUP_TYPE="config"
            shift
            ;;
        -d|--data-only)
            BACKUP_TYPE="data"
            shift
            ;;
        -k|--keys-only)
            BACKUP_TYPE="keys"
            shift
            ;;
        -o|--output)
            CUSTOM_OUTPUT="$2"
            shift 2
            ;;
        -n|--name)
            CUSTOM_NAME="$2"
            shift 2
            ;;
        -z|--compress)
            COMPRESS=true
            shift
            ;;
        --no-compress)
            COMPRESS=false
            shift
            ;;
        -e|--encrypt)
            ENCRYPT=true
            shift
            ;;
        -v|--verify)
            VERIFY=true
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            error "Unknown option: $1"
            usage
            exit 1
            ;;
    esac
done

# Set backup directory and name
if [ -n "$CUSTOM_OUTPUT" ]; then
    BACKUP_DIR="$CUSTOM_OUTPUT"
fi

if [ -n "$CUSTOM_NAME" ]; then
    BACKUP_NAME="$CUSTOM_NAME"
    FULL_BACKUP_PATH="$BACKUP_DIR/$BACKUP_NAME"
else
    FULL_BACKUP_PATH="$BACKUP_DIR/$BACKUP_NAME"
fi

# Create backup directory if it doesn't exist
create_backup_dir() {
    log "Creating backup directory: $BACKUP_DIR"
    mkdir -p "$BACKUP_DIR"
    chmod 700 "$BACKUP_DIR"
    success "Backup directory ready"
}

# Check available space
check_space() {
    log "Checking available disk space..."
    
    local obsidian_size=$(du -s "$HOME/.obsidian_os" 2>/dev/null | awk '{print $1}' || echo "0")
    local available_space=$(df "$BACKUP_DIR" | tail -1 | awk '{print $4}')
    
    # Add 50% buffer for compression overhead
    local required_space=$((obsidian_size * 3 / 2))
    
    if [ "$available_space" -lt "$required_space" ]; then
        error "Insufficient disk space for backup"
        error "Required: $(($required_space / 1024))MB, Available: $(($available_space / 1024))MB"
        exit 1
    fi
    
    success "Sufficient disk space available"
}

# Stop ObsidianOS if running
stop_obsidian() {
    log "Checking if ObsidianOS is running..."
    
    if pgrep -f "obsidian_os" >/dev/null; then
        warning "ObsidianOS is running. Stopping for consistent backup..."
        
        # Try graceful shutdown first
        if command -v systemctl >/dev/null && systemctl --user is-active obsidian-os >/dev/null 2>&1; then
            systemctl --user stop obsidian-os
        else
            pkill -f "obsidian_os" || true
        fi
        
        # Wait for processes to stop
        local timeout=30
        while [ $timeout -gt 0 ] && pgrep -f "obsidian_os" >/dev/null; do
            sleep 1
            ((timeout--))
        done
        
        if pgrep -f "obsidian_os" >/dev/null; then
            warning "Force killing remaining processes..."
            pkill -9 -f "obsidian_os" || true
        fi
        
        success "ObsidianOS stopped"
        RESTART_NEEDED=true
    else
        log "ObsidianOS is not running"
        RESTART_NEEDED=false
    fi
}

# Backup configuration files
backup_config() {
    log "Backing up configuration files..."
    
    local config_backup="$FULL_BACKUP_PATH/config"
    mkdir -p "$config_backup"
    
    if [ -d "$HOME/.obsidian_os/config" ]; then
        cp -r "$HOME/.obsidian_os/config"/* "$config_backup/"
        success "Configuration files backed up"
    else
        warning "Configuration directory not found"
    fi
}

# Backup cryptographic keys
backup_keys() {
    log "Backing up cryptographic keys..."
    
    local keys_backup="$FULL_BACKUP_PATH/keys"
    mkdir -p "$keys_backup"
    
    if [ -d "$HOME/.obsidian_os/keys" ]; then
        cp -r "$HOME/.obsidian_os/keys"/* "$keys_backup/"
        chmod -R 600 "$keys_backup"/*
        success "Cryptographic keys backed up"
    else
        warning "Keys directory not found"
    fi
}

# Backup data files
backup_data() {
    log "Backing up data files..."
    
    local data_backup="$FULL_BACKUP_PATH/data"
    mkdir -p "$data_backup"
    
    if [ -d "$HOME/.obsidian_os/data" ]; then
        cp -r "$HOME/.obsidian_os/data"/* "$data_backup/" 2>/dev/null || true
        success "Data files backed up"
    else
        warning "Data directory not found or empty"
    fi
}

# Backup logs (recent only)
backup_logs() {
    log "Backing up recent log files..."
    
    local logs_backup="$FULL_BACKUP_PATH/logs"
    mkdir -p "$logs_backup"
    
    if [ -d "$HOME/.obsidian_os/logs" ]; then
        # Only backup logs from last 7 days
        find "$HOME/.obsidian_os/logs" -name "*.log" -mtime -7 -exec cp {} "$logs_backup/" \; 2>/dev/null || true
        success "Recent log files backed up"
    else
        warning "Logs directory not found"
    fi
}

# Backup cache (metadata only)
backup_cache_metadata() {
    log "Backing up cache metadata..."
    
    local cache_backup="$FULL_BACKUP_PATH/cache_metadata"
    mkdir -p "$cache_backup"
    
    if [ -d "$HOME/.obsidian_os/cache" ]; then
        # Only backup cache configuration and metadata, not the actual cache data
        find "$HOME/.obsidian_os/cache" -name "*.meta" -o -name "*.index" -o -name "*.config" | \
            xargs -I {} cp {} "$cache_backup/" 2>/dev/null || true
        success "Cache metadata backed up"
    else
        warning "Cache directory not found"
    fi
}

# Create backup manifest
create_manifest() {
    log "Creating backup manifest..."
    
    local manifest="$FULL_BACKUP_PATH/MANIFEST.txt"
    
    cat > "$manifest" << EOF
ObsidianOS Backup Manifest
==========================

Backup Name: $BACKUP_NAME
Backup Type: $BACKUP_TYPE
Created: $(date)
Hostname: $(hostname)
User: $(whoami)
ObsidianOS Version: $(python3 -c "import obsidian_os; print(obsidian_os.__version__)" 2>/dev/null || echo "Unknown")

Backup Contents:
EOF

    if [ -d "$FULL_BACKUP_PATH/config" ]; then
        echo "- Configuration files" >> "$manifest"
        echo "  Files: $(find "$FULL_BACKUP_PATH/config" -type f | wc -l)" >> "$manifest"
    fi
    
    if [ -d "$FULL_BACKUP_PATH/keys" ]; then
        echo "- Cryptographic keys" >> "$manifest"
        echo "  Files: $(find "$FULL_BACKUP_PATH/keys" -type f | wc -l)" >> "$manifest"
    fi
    
    if [ -d "$FULL_BACKUP_PATH/data" ]; then
        echo "- Data files" >> "$manifest"
        echo "  Files: $(find "$FULL_BACKUP_PATH/data" -type f | wc -l)" >> "$manifest"
    fi
    
    if [ -d "$FULL_BACKUP_PATH/logs" ]; then
        echo "- Log files (recent)" >> "$manifest"
        echo "  Files: $(find "$FULL_BACKUP_PATH/logs" -type f | wc -l)" >> "$manifest"
    fi
    
    if [ -d "$FULL_BACKUP_PATH/cache_metadata" ]; then
        echo "- Cache metadata" >> "$manifest"
        echo "  Files: $(find "$FULL_BACKUP_PATH/cache_metadata" -type f | wc -l)" >> "$manifest"
    fi
    
    echo "" >> "$manifest"
    echo "Total Size: $(du -sh "$FULL_BACKUP_PATH" | awk '{print $1}')" >> "$manifest"
    
    success "Backup manifest created"
}

# Compress backup
compress_backup() {
    if [ "$COMPRESS" = true ]; then
        log "Compressing backup..."
        
        local compressed_file="${FULL_BACKUP_PATH}.tar.gz"
        
        cd "$BACKUP_DIR"
        tar -czf "$compressed_file" "$BACKUP_NAME"
        
        if [ $? -eq 0 ]; then
            rm -rf "$FULL_BACKUP_PATH"
            FULL_BACKUP_PATH="$compressed_file"
            success "Backup compressed: $(basename "$compressed_file")"
        else
            error "Compression failed"
            exit 1
        fi
    fi
}

# Encrypt backup
encrypt_backup() {
    if [ "$ENCRYPT" = true ]; then
        log "Encrypting backup..."
        
        # Check if gpg is available
        if ! command -v gpg >/dev/null; then
            error "GPG not found. Cannot encrypt backup."
            exit 1
        fi
        
        local encrypted_file="${FULL_BACKUP_PATH}.gpg"
        
        # Use symmetric encryption with passphrase
        echo "Enter passphrase for backup encryption:"
        gpg --symmetric --cipher-algo AES256 --output "$encrypted_file" "$FULL_BACKUP_PATH"
        
        if [ $? -eq 0 ]; then
            rm -f "$FULL_BACKUP_PATH"
            FULL_BACKUP_PATH="$encrypted_file"
            success "Backup encrypted: $(basename "$encrypted_file")"
        else
            error "Encryption failed"
            exit 1
        fi
    fi
}

# Verify backup
verify_backup() {
    if [ "$VERIFY" = true ]; then
        log "Verifying backup..."
        
        if [ "$ENCRYPT" = true ]; then
            warning "Cannot verify encrypted backup without decryption"
            return
        fi
        
        if [ "$COMPRESS" = true ]; then
            # Test compressed archive
            if tar -tzf "$FULL_BACKUP_PATH" >/dev/null 2>&1; then
                success "Compressed backup verified"
            else
                error "Backup verification failed"
                exit 1
            fi
        else
            # Check directory structure
            if [ -f "$FULL_BACKUP_PATH/MANIFEST.txt" ]; then
                success "Backup structure verified"
            else
                error "Backup verification failed - missing manifest"
                exit 1
            fi
        fi
    fi
}

# Restart ObsidianOS if it was running
restart_obsidian() {
    if [ "$RESTART_NEEDED" = true ]; then
        log "Restarting ObsidianOS..."
        
        if command -v systemctl >/dev/null && systemctl --user list-unit-files obsidian-os.service >/dev/null 2>&1; then
            systemctl --user start obsidian-os
        else
            # Start manually
            nohup "$HOME/.obsidian_os/start_obsidian.sh" >/dev/null 2>&1 &
        fi
        
        success "ObsidianOS restarted"
    fi
}

# Clean old backups
cleanup_old_backups() {
    log "Cleaning up old backups..."
    
    # Keep last 10 backups
    local backup_count=$(find "$BACKUP_DIR" -name "obsidian_backup_*" | wc -l)
    
    if [ "$backup_count" -gt 10 ]; then
        local to_delete=$((backup_count - 10))
        find "$BACKUP_DIR" -name "obsidian_backup_*" -type f -printf '%T@ %p\n' | \
            sort -n | head -n "$to_delete" | cut -d' ' -f2- | \
            xargs rm -f
        
        success "Cleaned up $to_delete old backups"
    else
        log "No old backups to clean up"
    fi
}

# Main backup function
perform_backup() {
    case $BACKUP_TYPE in
        "full")
            backup_config
            backup_keys
            backup_data
            backup_logs
            backup_cache_metadata
            ;;
        "config")
            backup_config
            ;;
        "data")
            backup_data
            backup_logs
            ;;
        "keys")
            backup_keys
            ;;
        *)
            error "Unknown backup type: $BACKUP_TYPE"
            exit 1
            ;;
    esac
}

# Main function
main() {
    echo "=========================================="
    echo "         ObsidianOS Backup Script"
    echo "=========================================="
    echo
    
    log "Starting $BACKUP_TYPE backup..."
    log "Backup will be created at: $FULL_BACKUP_PATH"
    
    create_backup_dir
    check_space
    stop_obsidian
    
    mkdir -p "$FULL_BACKUP_PATH"
    
    perform_backup
    create_manifest
    compress_backup
    encrypt_backup
    verify_backup
    
    restart_obsidian
    cleanup_old_backups
    
    echo
    echo "=========================================="
    success "Backup completed successfully!"
    echo "=========================================="
    echo
    echo "Backup Location: $FULL_BACKUP_PATH"
    echo "Backup Size: $(du -sh "$FULL_BACKUP_PATH" | awk '{print $1}')"
    echo
    echo "To restore from this backup:"
    echo "  ./restore.sh \"$FULL_BACKUP_PATH\""
    echo
}

# Run main function
main "$@"