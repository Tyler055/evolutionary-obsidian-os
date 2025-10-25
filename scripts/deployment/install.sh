#!/bin/bash

# ObsidianOS Installation Script
# This script automates the installation process for ObsidianOS

set -e  # Exit on any error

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

# Check if running as root
check_root() {
    if [[ $EUID -eq 0 ]]; then
        error "This script should not be run as root for security reasons"
        exit 1
    fi
}

# Check system requirements
check_requirements() {
    log "Checking system requirements..."
    
    # Check Python version
    if ! command -v python3 &> /dev/null; then
        error "Python 3 is not installed"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    REQUIRED_VERSION="3.9"
    
    if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 9) else 1)"; then
        error "Python $REQUIRED_VERSION or higher is required. Found: $PYTHON_VERSION"
        exit 1
    fi
    
    success "Python $PYTHON_VERSION found"
    
    # Check available disk space (minimum 100GB)
    AVAILABLE_SPACE=$(df . | tail -1 | awk '{print $4}')
    REQUIRED_SPACE=104857600  # 100GB in KB
    
    if [ "$AVAILABLE_SPACE" -lt "$REQUIRED_SPACE" ]; then
        error "Insufficient disk space. Required: 100GB, Available: $(($AVAILABLE_SPACE / 1024 / 1024))GB"
        exit 1
    fi
    
    success "Sufficient disk space available"
    
    # Check memory (minimum 16GB)
    TOTAL_MEM=$(free -m | awk 'NR==2{print $2}')
    REQUIRED_MEM=16384  # 16GB in MB
    
    if [ "$TOTAL_MEM" -lt "$REQUIRED_MEM" ]; then
        warning "Less than 16GB RAM detected. Performance may be impacted."
    else
        success "Sufficient memory available: ${TOTAL_MEM}MB"
    fi
}

# Install system dependencies
install_system_deps() {
    log "Installing system dependencies..."
    
    if command -v apt-get &> /dev/null; then
        # Ubuntu/Debian
        sudo apt-get update
        sudo apt-get install -y python3-dev python3-pip python3-venv git openssl build-essential
    elif command -v yum &> /dev/null; then
        # CentOS/RHEL
        sudo yum install -y python3-devel python3-pip git openssl-devel gcc gcc-c++ make
    elif command -v brew &> /dev/null; then
        # macOS
        brew install python git openssl
    else
        warning "Unknown package manager. Please install dependencies manually:"
        echo "  - Python 3.9+ development headers"
        echo "  - pip and venv"
        echo "  - git"
        echo "  - OpenSSL development libraries"
        echo "  - C/C++ compiler (gcc/clang)"
    fi
    
    success "System dependencies installed"
}

# Create virtual environment
create_venv() {
    log "Creating Python virtual environment..."
    
    if [ -d "obsidian_env" ]; then
        warning "Virtual environment already exists. Removing..."
        rm -rf obsidian_env
    fi
    
    python3 -m venv obsidian_env
    source obsidian_env/bin/activate
    
    # Upgrade pip
    pip install --upgrade pip setuptools wheel
    
    success "Virtual environment created and activated"
}

# Clone repository
clone_repository() {
    log "Cloning ObsidianOS repository..."
    
    if [ -d "obsidian-os" ]; then
        warning "Repository directory already exists. Updating..."
        cd obsidian-os
        git pull origin main
        cd ..
    else
        # Replace with actual repository URL
        git clone https://github.com/your-org/obsidian-os.git
    fi
    
    success "Repository cloned/updated"
}

# Install ObsidianOS
install_obsidian() {
    log "Installing ObsidianOS..."
    
    cd obsidian-os
    
    # Install in development mode
    pip install -e .
    
    # Verify installation
    python -c "import obsidian_os; print('ObsidianOS imported successfully')"
    
    success "ObsidianOS installed successfully"
}

# Create directory structure
create_directories() {
    log "Creating directory structure..."
    
    mkdir -p ~/.obsidian_os/{config,data,logs,cache,backups,keys}
    
    # Set proper permissions
    chmod 700 ~/.obsidian_os
    chmod 700 ~/.obsidian_os/keys
    chmod 755 ~/.obsidian_os/{config,data,logs,cache,backups}
    
    success "Directory structure created"
}

# Initialize configuration
init_config() {
    log "Initializing configuration..."
    
    python -m obsidian_os.setup.init_config
    
    # Set secure permissions on config files
    chmod 600 ~/.obsidian_os/config/*.yaml
    
    success "Configuration initialized"
}

# Generate cryptographic keys
generate_keys() {
    log "Generating cryptographic keys..."
    
    python -m obsidian_os.security.setup_keys
    
    # Secure key files
    chmod 600 ~/.obsidian_os/keys/*
    
    success "Cryptographic keys generated"
}

# Run health check
health_check() {
    log "Running system health check..."
    
    python -m obsidian_os.utils.health_check
    
    if [ $? -eq 0 ]; then
        success "Health check passed"
    else
        error "Health check failed. Please review the output above."
        exit 1
    fi
}

# Create startup script
create_startup_script() {
    log "Creating startup script..."
    
    cat > ~/.obsidian_os/start_obsidian.sh << 'EOF'
#!/bin/bash

# ObsidianOS Startup Script

# Activate virtual environment
source ~/obsidian_env/bin/activate

# Change to ObsidianOS directory
cd ~/obsidian-os

# Start ObsidianOS
python -m obsidian_os.main "$@"
EOF

    chmod +x ~/.obsidian_os/start_obsidian.sh
    
    success "Startup script created at ~/.obsidian_os/start_obsidian.sh"
}

# Create systemd service (Linux only)
create_systemd_service() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        log "Creating systemd service..."
        
        cat > ~/.config/systemd/user/obsidian-os.service << EOF
[Unit]
Description=ObsidianOS AI Operating System
After=network.target

[Service]
Type=simple
ExecStart=$HOME/.obsidian_os/start_obsidian.sh
Restart=always
RestartSec=10
Environment=PATH=$HOME/obsidian_env/bin:/usr/local/bin:/usr/bin:/bin
WorkingDirectory=$HOME/obsidian-os

[Install]
WantedBy=default.target
EOF

        # Enable user systemd services
        systemctl --user daemon-reload
        systemctl --user enable obsidian-os.service
        
        success "Systemd service created and enabled"
    else
        log "Skipping systemd service creation (not on Linux)"
    fi
}

# Main installation function
main() {
    echo "=========================================="
    echo "       ObsidianOS Installation Script     "
    echo "=========================================="
    echo
    
    check_root
    check_requirements
    install_system_deps
    create_venv
    clone_repository
    install_obsidian
    create_directories
    init_config
    generate_keys
    health_check
    create_startup_script
    create_systemd_service
    
    echo
    echo "=========================================="
    success "ObsidianOS installation completed successfully!"
    echo "=========================================="
    echo
    echo "Next steps:"
    echo "1. Review configuration files in ~/.obsidian_os/config/"
    echo "2. Start ObsidianOS: ~/.obsidian_os/start_obsidian.sh"
    echo "3. Monitor status: python -m obsidian_os.utils.status"
    echo "4. View documentation: docs/deployment/"
    echo
    echo "For support, see: docs/deployment/TROUBLESHOOTING.md"
}

# Run main function
main "$@"