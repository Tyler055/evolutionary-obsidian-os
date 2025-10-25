#!/bin/bash
# Restore script for ObsidianOS
# Usage: ./restore.sh --backup-path PATH [--type full|config|database] [--verify] [--no-stop-service]

set -euo pipefail

# Default values
BACKUP_PATH=""
RESTORE_TYPE="full"
VERIFY_RESTORE=true
STOP_SERVICE=true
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
        --backup-path)
            BACKUP_PATH="$2"
            shift 2
            ;;
        --type)
            RESTORE_TYPE="$2"
            shift 2
            ;;
        --no-verify)
            VERIFY_RESTORE=false
            shift
            ;;
        --no-stop-service)
            STOP_SERVICE=false
            shift
            ;;
        --help)
            echo "Usage: $0 --backup-path PATH [OPTIONS]"
            echo "Options:"
            echo "  --backup-path PATH    Path to backup file or directory"
            echo "  --type TYPE          Restore type (full|config|database)"
            echo "  --no-verify          Skip restore verification"
            echo "  --no-stop-service    Don't stop ObsidianOS service"
            echo "  --help              Show this help"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Validate arguments
if [[ -z "$BACKUP_PATH" ]]; then
    echo "Error: --backup-path is required"
    exit 1
fi

if [[ ! -e "$BACKUP_PATH" ]]; then
    echo "Error: Backup path does not exist: $BACKUP_PATH"
    exit 1
fi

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

# Create backup of current system before restore
backup_current_system() {
    log "Creating backup of current system..."
    
    local current_backup_dir="/tmp/obsidian-pre-restore-$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$current_backup_dir"
    
    # Backup current configuration
    if [[ -d "$INSTALL_DIR/config" ]]; then
        cp -r "$INSTALL_DIR/config" "$current_backup_dir/"
    fi
    
    # Backup current database
    if sudo -u obsidian pg_dump obsidian_os > "$current_backup_dir/current_database.sql" 2>/dev/null; then
        success "Current system backed up to: $current_backup_dir"
    else
        warning "Could not backup current database"
    fi
    
    echo "$current_backup_dir"
}

# Stop ObsidianOS service
stop_service() {
    if [[ "$STOP_SERVICE" == "true" ]]; then
        log "Stopping ObsidianOS service..."
        
        if systemctl is-active --quiet obsidian-os; then
            sudo systemctl stop obsidian-os
            success "ObsidianOS service stopped"
        else
            log "ObsidianOS service was not running"
        fi
    fi
}

# Start ObsidianOS service
start_service() {
    if [[ "$STOP_SERVICE" == "true" ]]; then
        log "Starting ObsidianOS service..."
        
        sudo systemctl start obsidian-os
        
        # Wait for service to be ready
        local retries=0
        while [[ $retries -lt 30 ]]; do
            if systemctl is-active --quiet obsidian-os; then
                success "ObsidianOS service started"
                return 0
            fi
            sleep 2
            ((retries++))
        done
        
        error "ObsidianOS service failed to start"
        return 1
    fi
}

# Extract backup if it's an archive
extract_backup() {
    local backup_path="$1"
    local extract_dir="/tmp/obsidian-restore-$(date +%Y%m%d_%H%M%S)"
    
    if [[ -f "$backup_path" ]]; then
        log "Extracting backup archive..."
        
        mkdir -p "$extract_dir"
        
        # Handle different archive types
        if [[ "$backup_path" == *.tar.gz.enc ]]; then
            # Encrypted archive
            if command -v gpg &> /dev/null; then
                local decrypted_file="${backup_path%.enc}"
                gpg --decrypt "$backup_path" > "$decrypted_file"
                tar -xzf "$decrypted_file" -C "$extract_dir"
                rm "$decrypted_file"
            else
                error "GPG not available for decryption"
                return 1
            fi
        elif [[ "$backup_path" == *.tar.gz ]]; then
            tar -xzf "$backup_path" -C "$extract_dir"
        else
            error "Unsupported backup format"
            return 1
        fi
        
        # Find the actual backup directory
        local backup_dir=$(find "$extract_dir" -maxdepth 2 -type d -name "*[0-9]*" | head -1)
        if [[ -z "$backup_dir" ]]; then
            backup_dir="$extract_dir"
        fi
        
        success "Backup extracted to: $backup_dir"
        echo "$backup_dir"
    else
        # Backup path is already a directory
        echo "$backup_path"
    fi
}

# Restore configuration
restore_config() {
    local backup_dir="$1"
    log "Restoring configuration..."
    
    local config_source=""
    
    # Find configuration in backup
    if [[ -d "$backup_dir/config" ]]; then
        config_source="$backup_dir/config"
    elif [[ -f "$backup_dir/config.tar.gz" ]]; then
        # Extract compressed config
        local temp_dir="/tmp/config-restore-$$"
        mkdir -p "$temp_dir"
        tar -xzf "$backup_dir/config.tar.gz" -C "$temp_dir"
        config_source="$temp_dir/config"
    else
        error "Configuration not found in backup"
        return 1
    fi
    
    # Backup current config
    if [[ -d "$INSTALL_DIR/config" ]]; then
        sudo mv "$INSTALL_DIR/config" "$INSTALL_DIR/config.backup.$(date +%s)"
    fi
    
    # Restore configuration
    sudo cp -r "$config_source" "$INSTALL_DIR/"
    sudo chown -R obsidian:obsidian "$INSTALL_DIR/config"
    
    success "Configuration restored"
}

# Restore database
restore_database() {
    local backup_dir="$1"
    log "Restoring database..."
    
    local db_source=""
    
    # Find database backup
    if [[ -f "$backup_dir/database.sql" ]]; then
        db_source="$backup_dir/database.sql"
    elif [[ -f "$backup_dir/database.sql.gz" ]]; then
        # Decompress database backup
        local temp_file="/tmp/database-restore-$$.sql"
        gunzip -c "$backup_dir/database.sql.gz" > "$temp_file"
        db_source="$temp_file"
    else
        error "Database backup not found"
        return 1
    fi
    
    # Drop and recreate database
    sudo -u postgres dropdb obsidian_os || true
    sudo -u postgres createdb obsidian_os -O obsidian
    
    # Restore database
    if sudo -u obsidian psql obsidian_os < "$db_source"; then
        success "Database restored"
        
        # Clean up temporary file if created
        if [[ "$db_source" == /tmp/* ]]; then
            rm -f "$db_source"
        fi
    else
        error "Database restore failed"
        return 1
    fi
}

# Restore AI models
restore_models() {
    local backup_dir="$1"
    log "Restoring AI models..."
    
    local models_source=""
    
    # Find models in backup
    if [[ -d "$backup_dir/models" ]]; then
        models_source="$backup_dir/models"
    elif [[ -f "$backup_dir/models.tar.gz" ]]; then
        # Extract compressed models
        local temp_dir="/tmp/models-restore-$$"
        mkdir -p "$temp_dir"
        tar -xzf "$backup_dir/models.tar.gz" -C "$temp_dir"
        models_source="$temp_dir/models"
    else
        warning "Models not found in backup, skipping"
        return 0
    fi
    
    # Backup current models
    if [[ -d "$INSTALL_DIR/models" ]]; then
        sudo mv "$INSTALL_DIR/models" "$INSTALL_DIR/models.backup.$(date +%s)"
    fi
    
    # Restore models
    sudo cp -r "$models_source" "$INSTALL_DIR/"
    sudo chown -R obsidian:obsidian "$INSTALL_DIR/models"
    
    success "AI models restored"
}

# Restore system state
restore_system_state() {
    local backup_dir="$1"
    log "Restoring system state..."
    
    local state_source=""
    
    # Find system state backup
    if [[ -f "$backup_dir/system_state.json" ]]; then
        state_source="$backup_dir/system_state.json"
    elif [[ -f "$backup_dir/system_state.json.gz" ]]; then
        # Decompress state backup
        local temp_file="/tmp/system_state-restore-$$.json"
        gunzip -c "$backup_dir/system_state.json.gz" > "$temp_file"
        state_source="$temp_file"
    else
        warning "System state not found in backup, skipping"
        return 0
    fi
    
    # Restore system state
    cd "$INSTALL_DIR/src"
    source ../venv/bin/activate
    
    if python -m obsidian_os.utils.state_restore --input "$state_source"; then
        success "System state restored"
        
        # Clean up temporary file if created
        if [[ "$state_source" == /tmp/* ]]; then
            rm -f "$state_source"
        fi
    else
        error "System state restore failed"
        return 1
    fi
}

# Restore golden image
restore_golden_image() {
    local backup_dir="$1"
    log "Restoring golden image..."
    
    local golden_source=""
    
    # Find golden image backup
    if [[ -f "$backup_dir/golden_image.snapshot" ]]; then
        golden_source="$backup_dir/golden_image.snapshot"
    elif [[ -f "$backup_dir/golden_image.snapshot.gz" ]]; then
        # Decompress golden image
        local temp_file="/tmp/golden_image-restore-$$.snapshot"
        gunzip -c "$backup_dir/golden_image.snapshot.gz" > "$temp_file"
        golden_source="$temp_file"
    else
        warning "Golden image not found in backup, skipping"
        return 0
    fi
    
    # Restore golden image
    sudo cp "$golden_source" "$INSTALL_DIR/data/golden_image.snapshot"
    sudo chown obsidian:obsidian "$INSTALL_DIR/data/golden_image.snapshot"
    
    success "Golden image restored"
    
    # Clean up temporary file if created
    if [[ "$golden_source" == /tmp/* ]]; then
        rm -f "$golden_source"
    fi
}

# Verify restore
verify_restore() {
    if [[ "$VERIFY_RESTORE" != "true" ]]; then
        return 0
    fi
    
    log "Verifying restore..."
    
    # Check configuration
    if [[ ! -f "$INSTALL_DIR/config/production.yml" ]]; then
        error "Configuration file missing after restore"
        return 1
    fi
    
    # Check database
    if ! sudo -u obsidian psql -d obsidian_os -c "SELECT 1;" >/dev/null 2>&1; then
        error "Database not accessible after restore"
        return 1
    fi
    
    # Run system health check if service is running
    if systemctl is-active --quiet obsidian-os; then
        cd "$INSTALL_DIR/src"
        source ../venv/bin/activate
        
        if python -m obsidian_os.utils.health_check --quick; then
            success "System health check passed"
        else
            warning "System health check failed"
        fi
    fi
    
    success "Restore verification completed"
}

# Show backup manifest
show_manifest() {
    local backup_dir="$1"
    
    if [[ -f "$backup_dir/MANIFEST" ]]; then
        log "Backup manifest:"
        cat "$backup_dir/MANIFEST"
        echo ""
    fi
}

# Main restore function
main() {
    echo "=== ObsidianOS Restore ==="
    echo "Backup Path: $BACKUP_PATH"
    echo "Restore Type: $RESTORE_TYPE"
    echo "Verify: $VERIFY_RESTORE"
    echo "Stop Service: $STOP_SERVICE"
    echo "Timestamp: $(date)"
    echo ""
    
    # Create backup of current system
    local current_backup=$(backup_current_system)
    
    # Extract backup if needed
    local backup_dir=$(extract_backup "$BACKUP_PATH")
    
    # Show backup manifest
    show_manifest "$backup_dir"
    
    # Stop service
    stop_service
    
    # Perform restore based on type
    case "$RESTORE_TYPE" in
        "full")
            log "Performing full restore..."
            restore_config "$backup_dir"
            restore_database "$backup_dir"
            restore_models "$backup_dir"
            restore_system_state "$backup_dir"
            restore_golden_image "$backup_dir"
            ;;
        "config")
            log "Performing configuration restore..."
            restore_config "$backup_dir"
            ;;
        "database")
            log "Performing database restore..."
            restore_database "$backup_dir"
            ;;
        *)
            error "Unknown restore type: $RESTORE_TYPE"
            exit 1
            ;;
    esac
    
    # Start service
    start_service
    
    # Verify restore
    verify_restore
    
    success "=== Restore Completed Successfully ==="
    
    log "Current system backup saved to: $current_backup"
    log "If you need to rollback, use: ./restore.sh --backup-path $current_backup"
    
    # Clean up temporary extraction directory if created
    if [[ "$backup_dir" == /tmp/* && -d "$backup_dir" ]]; then
        rm -rf "$backup_dir"
    fi
}

# Run main function
main "$@"