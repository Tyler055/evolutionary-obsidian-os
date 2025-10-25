#!/bin/bash
# Automated ObsidianOS Production Deployment Script
# Usage: ./automated_deploy.sh [--config config_file] [--environment prod|staging]

set -euo pipefail

# Default values
CONFIG_FILE=""
ENVIRONMENT="prod"
INSTALL_DIR="/opt/obsidian-os"
BACKUP_EXISTING=true
VERIFY_DEPLOYMENT=true

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --config)
            CONFIG_FILE="$2"
            shift 2
            ;;
        --environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --install-dir)
            INSTALL_DIR="$2"
            shift 2
            ;;
        --no-backup)
            BACKUP_EXISTING=false
            shift
            ;;
        --no-verify)
            VERIFY_DEPLOYMENT=false
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo "Options:"
            echo "  --config FILE         Configuration file to use"
            echo "  --environment ENV     Environment (prod|staging)"
            echo "  --install-dir DIR     Installation directory"
            echo "  --no-backup          Skip backing up existing installation"
            echo "  --no-verify          Skip deployment verification"
            echo "  --help               Show this help message"
            exit 0
            ;;
        *)
            error "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Validate environment
if [[ "$ENVIRONMENT" != "prod" && "$ENVIRONMENT" != "staging" ]]; then
    error "Environment must be 'prod' or 'staging'"
    exit 1
fi

# Check if running as root
if [[ $EUID -eq 0 ]]; then
    error "This script should not be run as root"
    exit 1
fi

# Check sudo access
if ! sudo -n true 2>/dev/null; then
    error "This script requires sudo access"
    exit 1
fi

log "Starting ObsidianOS deployment for environment: $ENVIRONMENT"

# Pre-deployment checks
check_prerequisites() {
    log "Checking prerequisites..."
    
    # Check OS compatibility
    if ! grep -q "Ubuntu\|Red Hat\|CentOS" /etc/os-release; then
        error "Unsupported operating system"
        exit 1
    fi
    
    # Check Python version
    if ! python3.11 --version >/dev/null 2>&1; then
        error "Python 3.11 is required but not installed"
        exit 1
    fi
    
    # Check Docker
    if ! docker --version >/dev/null 2>&1; then
        error "Docker is required but not installed"
        exit 1
    fi
    
    # Check available disk space (minimum 50GB)
    AVAILABLE_SPACE=$(df "$INSTALL_DIR" 2>/dev/null | awk 'NR==2 {print $4}' || echo "0")
    if [[ $AVAILABLE_SPACE -lt 52428800 ]]; then  # 50GB in KB
        error "Insufficient disk space. At least 50GB required."
        exit 1
    fi
    
    # Check memory (minimum 16GB)
    TOTAL_MEM=$(free -m | awk 'NR==2{print $2}')
    if [[ $TOTAL_MEM -lt 16384 ]]; then
        error "Insufficient memory. At least 16GB required."
        exit 1
    fi
    
    success "Prerequisites check passed"
}

# Backup existing installation
backup_existing() {
    if [[ "$BACKUP_EXISTING" == "true" && -d "$INSTALL_DIR" ]]; then
        log "Backing up existing installation..."
        
        BACKUP_DIR="/tmp/obsidian-backup-$(date +%Y%m%d_%H%M%S)"
        sudo mkdir -p "$BACKUP_DIR"
        
        # Stop services if running
        if systemctl is-active --quiet obsidian-os; then
            log "Stopping ObsidianOS service..."
            sudo systemctl stop obsidian-os
        fi
        
        # Create backup
        sudo tar -czf "$BACKUP_DIR/obsidian-os-backup.tar.gz" -C "$INSTALL_DIR" . 2>/dev/null || true
        
        success "Backup created at $BACKUP_DIR"
    fi
}

# Install system dependencies
install_dependencies() {
    log "Installing system dependencies..."
    
    # Update package lists
    sudo apt update
    
    # Install required packages
    sudo apt install -y \
        python3.11 \
        python3.11-venv \
        python3-pip \
        docker.io \
        docker-compose-plugin \
        postgresql-client \
        redis-tools \
        nginx \
        certbot \
        python3-certbot-nginx \
        htop \
        iotop \
        nethogs \
        fail2ban \
        ufw \
        git \
        curl \
        wget \
        unzip
    
    # Enable Docker service
    sudo systemctl enable docker
    sudo systemctl start docker
    
    success "System dependencies installed"
}

# Create system user and directories
setup_system_user() {
    log "Setting up system user and directories..."
    
    # Create obsidian user if it doesn't exist
    if ! id "obsidian" &>/dev/null; then
        sudo useradd -m -s /bin/bash obsidian
        sudo usermod -aG docker obsidian
    fi
    
    # Create directory structure
    sudo mkdir -p "$INSTALL_DIR"/{config,data,logs,backups,models,scripts}
    sudo chown -R obsidian:obsidian "$INSTALL_DIR"
    
    success "System user and directories created"
}

# Download and install ObsidianOS
install_obsidian_os() {
    log "Installing ObsidianOS..."
    
    # Switch to obsidian user context
    sudo -u obsidian bash << 'EOF'
set -euo pipefail

INSTALL_DIR="/opt/obsidian-os"
cd "$INSTALL_DIR"

# Clone repository (replace with actual repository URL)
if [[ ! -d "src" ]]; then
    git clone https://github.com/your-org/evolutionary-obsidian-os.git src
else
    cd src
    git pull origin main
    cd ..
fi

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install Python dependencies
cd src
pip install --upgrade pip
pip install -e .

# Install production requirements
if [[ -f "requirements-prod.txt" ]]; then
    pip install -r requirements-prod.txt
fi

cd ..
EOF
    
    success "ObsidianOS installed"
}

# Configure database
setup_database() {
    log "Setting up database..."
    
    # Install PostgreSQL if not present
    if ! command -v psql &> /dev/null; then
        sudo apt install -y postgresql postgresql-contrib
        sudo systemctl enable postgresql
        sudo systemctl start postgresql
    fi
    
    # Create database and user
    sudo -u postgres bash << 'EOF'
set -euo pipefail

# Create user if not exists
if ! psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='obsidian'" | grep -q 1; then
    createuser obsidian
fi

# Create database if not exists
if ! psql -lqt | cut -d \| -f 1 | grep -qw obsidian_os; then
    createdb obsidian_os -O obsidian
fi

# Set password (you should change this in production)
psql -c "ALTER USER obsidian PASSWORD 'obsidian_secure_password';"
EOF
    
    success "Database configured"
}

# Generate configuration files
generate_config() {
    log "Generating configuration files..."
    
    # Copy configuration template
    CONFIG_TEMPLATE="deployment/config_templates/${ENVIRONMENT}.yml"
    if [[ -n "$CONFIG_FILE" && -f "$CONFIG_FILE" ]]; then
        sudo -u obsidian cp "$CONFIG_FILE" "$INSTALL_DIR/config/production.yml"
    elif [[ -f "$CONFIG_TEMPLATE" ]]; then
        sudo -u obsidian cp "$CONFIG_TEMPLATE" "$INSTALL_DIR/config/production.yml"
    else
        # Generate default configuration
        sudo -u obsidian tee "$INSTALL_DIR/config/production.yml" > /dev/null << 'EOF'
system:
  environment: production
  debug: false
  log_level: INFO
  data_dir: /opt/obsidian-os/data
  backup_dir: /opt/obsidian-os/backups

database:
  type: postgresql
  host: localhost
  port: 5432
  name: obsidian_os
  user: obsidian
  password: obsidian_secure_password

security:
  secret_key: CHANGE_THIS_SECRET_KEY_IN_PRODUCTION
  jwt_expiry: 3600

ai_components:
  super_ai_alpha:
    model_path: /opt/obsidian-os/models/alpha
    max_memory: 8GB
  super_ai_omega:
    model_path: /opt/obsidian-os/models/omega
    max_memory: 8GB

performance:
  adaptive_fidelity:
    enabled: true
    min_confidence: 0.85
  caching:
    l0_size: 1GB
    l1_size: 4GB
    l2_size: 16GB

monitoring:
  prometheus:
    enabled: true
    port: 9090
  grafana:
    enabled: true
    port: 3000
EOF
    fi
    
    # Generate environment file
    sudo -u obsidian tee "$INSTALL_DIR/.env" > /dev/null << 'EOF'
DB_PASSWORD=obsidian_secure_password
SECRET_KEY=your_256_bit_secret_key_change_this_in_production
JWT_SECRET=your_jwt_secret_key_change_this_in_production
LOG_LEVEL=INFO
EOF
    
    # Set proper permissions
    sudo chmod 600 "$INSTALL_DIR/.env"
    sudo chmod 644 "$INSTALL_DIR/config/production.yml"
    
    success "Configuration files generated"
}

# Initialize system
initialize_system() {
    log "Initializing ObsidianOS system..."
    
    sudo -u obsidian bash << 'EOF'
set -euo pipefail

INSTALL_DIR="/opt/obsidian-os"
cd "$INSTALL_DIR/src"
source ../venv/bin/activate

# Generate cryptographic keys
python -m obsidian_os.security.key_generator \
    --output ../config/keys \
    --type production

# Initialize database schema
python -m obsidian_os.utils.db_init \
    --config ../config/production.yml

# Create initial golden image
python -m obsidian_os.recovery.create_golden_image \
    --output ../data/golden_image_initial.snapshot
EOF
    
    # Set key permissions
    sudo chmod 600 "$INSTALL_DIR/config/keys"/*
    
    success "System initialized"
}

# Setup systemd service
setup_service() {
    log "Setting up systemd service..."
    
    sudo tee /etc/systemd/system/obsidian-os.service > /dev/null << EOF
[Unit]
Description=Evolutionary ObsidianOS
After=network.target postgresql.service redis.service
Requires=postgresql.service

[Service]
Type=forking
User=obsidian
Group=obsidian
WorkingDirectory=$INSTALL_DIR/src
Environment=PATH=$INSTALL_DIR/venv/bin
ExecStart=$INSTALL_DIR/venv/bin/python -m obsidian_os.main --daemon --config $INSTALL_DIR/config/production.yml
ExecReload=/bin/kill -HUP \$MAINPID
ExecStop=/bin/kill -TERM \$MAINPID
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd and enable service
    sudo systemctl daemon-reload
    sudo systemctl enable obsidian-os
    
    success "Systemd service configured"
}

# Configure firewall
setup_firewall() {
    log "Configuring firewall..."
    
    # Reset UFW to defaults
    sudo ufw --force reset
    
    # Set default policies
    sudo ufw default deny incoming
    sudo ufw default allow outgoing
    
    # Allow SSH (be careful not to lock yourself out)
    sudo ufw allow ssh
    
    # Allow ObsidianOS ports
    sudo ufw allow 8080/tcp comment 'ObsidianOS Persona Interface'
    sudo ufw allow 8443/tcp comment 'ObsidianOS Admin Interface'
    
    # Allow monitoring ports (restrict to local network if needed)
    sudo ufw allow 9090/tcp comment 'Prometheus'
    sudo ufw allow 3000/tcp comment 'Grafana'
    
    # Enable firewall
    sudo ufw --force enable
    
    success "Firewall configured"
}

# Start services
start_services() {
    log "Starting services..."
    
    # Start PostgreSQL if not running
    sudo systemctl start postgresql
    
    # Start ObsidianOS
    sudo systemctl start obsidian-os
    
    # Wait for service to be ready
    sleep 10
    
    success "Services started"
}

# Verify deployment
verify_deployment() {
    if [[ "$VERIFY_DEPLOYMENT" != "true" ]]; then
        return 0
    fi
    
    log "Verifying deployment..."
    
    # Check service status
    if ! systemctl is-active --quiet obsidian-os; then
        error "ObsidianOS service is not running"
        return 1
    fi
    
    # Check system health
    sudo -u obsidian bash << 'EOF'
set -euo pipefail

INSTALL_DIR="/opt/obsidian-os"
cd "$INSTALL_DIR/src"
source ../venv/bin/activate

# Run health check
python -m obsidian_os.utils.health_check --comprehensive
EOF
    
    # Check if ports are listening
    if ! netstat -tuln | grep -q ":8080"; then
        warning "Persona interface port (8080) not listening"
    fi
    
    if ! netstat -tuln | grep -q ":8443"; then
        warning "Admin interface port (8443) not listening"
    fi
    
    success "Deployment verification completed"
}

# Install monitoring stack
setup_monitoring() {
    log "Setting up monitoring stack..."
    
    # Install Redis for caching
    sudo apt install -y redis-server
    sudo systemctl enable redis-server
    sudo systemctl start redis-server
    
    # Setup Prometheus (basic installation)
    if ! command -v prometheus &> /dev/null; then
        PROMETHEUS_VERSION="2.45.0"
        cd /tmp
        wget "https://github.com/prometheus/prometheus/releases/download/v${PROMETHEUS_VERSION}/prometheus-${PROMETHEUS_VERSION}.linux-amd64.tar.gz"
        tar xzf "prometheus-${PROMETHEUS_VERSION}.linux-amd64.tar.gz"
        sudo mv "prometheus-${PROMETHEUS_VERSION}.linux-amd64/prometheus" /usr/local/bin/
        sudo mv "prometheus-${PROMETHEUS_VERSION}.linux-amd64/promtool" /usr/local/bin/
        rm -rf "prometheus-${PROMETHEUS_VERSION}.linux-amd64"*
    fi
    
    # Copy Prometheus configuration
    sudo mkdir -p /etc/prometheus
    sudo cp deployment/prometheus.yml /etc/prometheus/
    
    success "Monitoring stack configured"
}

# Main deployment function
main() {
    log "=== ObsidianOS Automated Deployment Started ==="
    
    check_prerequisites
    backup_existing
    install_dependencies
    setup_system_user
    install_obsidian_os
    setup_database
    generate_config
    initialize_system
    setup_service
    setup_firewall
    setup_monitoring
    start_services
    verify_deployment
    
    success "=== ObsidianOS Deployment Completed Successfully ==="
    
    log "Next steps:"
    log "1. Review configuration in $INSTALL_DIR/config/production.yml"
    log "2. Change default passwords in $INSTALL_DIR/.env"
    log "3. Configure SSL certificates for production use"
    log "4. Set up external monitoring and alerting"
    log "5. Review firewall rules for your network environment"
    
    log "ObsidianOS is now running and accessible at:"
    log "- Persona Interface: http://localhost:8080"
    log "- Admin Interface: http://localhost:8443"
    log "- Prometheus: http://localhost:9090"
    log "- Grafana: http://localhost:3000"
}

# Run main function
main "$@"