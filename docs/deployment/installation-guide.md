# ObsidianOS Installation Guide

## Overview

This guide provides step-by-step instructions for installing and configuring the Evolutionary ObsidianOS system. ObsidianOS is a self-optimizing AI operating system that requires careful setup to ensure proper security and performance.

## System Requirements

### Minimum Hardware Requirements

- **CPU**: 8-core processor (Intel i7/AMD Ryzen 7 or equivalent)
- **RAM**: 16 GB minimum, 32 GB recommended
- **Storage**: 100 GB available disk space (SSD recommended)
- **Network**: Stable internet connection for initial setup

### Recommended Hardware Requirements

- **CPU**: 16-core processor with hardware acceleration support
- **RAM**: 64 GB for optimal performance
- **Storage**: 500 GB NVMe SSD
- **GPU**: NVIDIA GPU with CUDA support (optional, for accelerated inference)
- **Network**: High-speed internet connection (100+ Mbps)

### Software Requirements

- **Operating System**:
  - Linux (Ubuntu 20.04+ or CentOS 8+)
  - macOS 11.0+
  - Windows 10/11 (with WSL2 for Linux compatibility)
- **Python**: 3.9 or higher
- **Docker**: 20.10+ (optional, for containerized deployment)
- **Git**: Latest version

## Pre-Installation Setup

### 1. System Preparation

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y  # Ubuntu/Debian
# OR
sudo yum update -y  # CentOS/RHEL

# Install required system dependencies
sudo apt install -y python3 python3-pip python3-venv git curl wget
```

### 2. Security Configuration

```bash
# Create dedicated user for ObsidianOS
sudo useradd -m -s /bin/bash obsidian
sudo usermod -aG sudo obsidian

# Set up secure directories
sudo mkdir -p /opt/obsidian-os
sudo chown obsidian:obsidian /opt/obsidian-os
sudo chmod 750 /opt/obsidian-os
```

### 3. Network Configuration

```bash
# Configure firewall (adjust ports as needed)
sudo ufw allow 8080/tcp  # Web dashboard
sudo ufw allow 22/tcp    # SSH
sudo ufw enable
```

## Installation Process

### Method 1: Source Installation (Recommended)

#### Step 1: Clone Repository

```bash
# Switch to obsidian user
sudo su - obsidian

# Clone the repository
cd /opt/obsidian-os
git clone https://github.com/your-org/obsidian-os.git .
```

#### Step 2: Create Virtual Environment

```bash
# Create Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Upgrade pip
pip install --upgrade pip setuptools wheel
```

#### Step 3: Install Dependencies

```bash
# Install ObsidianOS and dependencies
pip install -e .

# Install additional security dependencies
pip install cryptography>=3.4.8 pycryptodome>=3.15.0
```

#### Step 4: Initialize Configuration

```bash
# Create configuration directory
mkdir -p ~/.obsidian-os/config

# Generate initial configuration
python -m obsidian_os.setup.init_config
```

### Method 2: Docker Installation

#### Step 1: Pull Docker Image

```bash
# Pull the official ObsidianOS image
docker pull obsidian-os:latest
```

#### Step 2: Create Docker Compose Configuration

Create `docker-compose.yml`:

```yaml
version: "3.8"

services:
  obsidian-os:
    image: obsidian-os:latest
    container_name: obsidian-os-main
    restart: unless-stopped
    ports:
      - "8080:8080"
    volumes:
      - ./config:/app/config
      - ./data:/app/data
      - ./logs:/app/logs
    environment:
      - OBSIDIAN_ENV=production
      - OBSIDIAN_LOG_LEVEL=INFO
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    cap_add:
      - NET_BIND_SERVICE
```

#### Step 3: Start Services

```bash
# Start ObsidianOS services
docker-compose up -d

# Verify services are running
docker-compose ps
```

## Initial Configuration

### 1. Security Setup

#### Generate Cryptographic Keys

```bash
# Generate master encryption keys
python -m obsidian_os.security.setup_keys

# Initialize key rotation schedule
python -m obsidian_os.security.init_rotation
```

#### Configure Authentication

```bash
# Set up initial admin credentials
python -m obsidian_os.setup.create_admin

# Configure multi-factor authentication
python -m obsidian_os.security.setup_mfa
```

### 2. System Configuration

#### Edit Main Configuration

Edit `/opt/obsidian-os/config/system.yaml`:

```yaml
system:
  name: "ObsidianOS-Production"
  environment: "production"
  debug: false

security:
  encryption_enabled: true
  key_rotation_interval: 3600 # 1 hour
  consensus_threshold: 0.67

performance:
  adaptive_fidelity: true
  max_concurrent_requests: 100
  cache_size_mb: 1024

monitoring:
  metrics_enabled: true
  dashboard_port: 8080
  log_level: "INFO"
```

#### Configure Component Settings

Edit `/opt/obsidian-os/config/components.yaml`:

```yaml
super_ai_alpha:
  enabled: true
  max_managed_components: 3
  prediction_horizon: 5

super_ai_omega:
  enabled: true
  risk_assessment_interval: 300
  anomaly_threshold: 0.8

bridger:
  node_count: 3
  consensus_timeout: 30
  threat_levels: ["LOW", "MEDIUM", "HIGH"]

persona:
  session_timeout: 1800
  max_concurrent_sessions: 50
  nlp_model: "simplified"
```

### 3. Network Configuration

#### Configure Service Endpoints

Edit `/opt/obsidian-os/config/network.yaml`:

```yaml
endpoints:
  dashboard:
    host: "0.0.0.0"
    port: 8080
    ssl_enabled: true

  api:
    host: "127.0.0.1"
    port: 8081
    rate_limit: 1000

security:
  allowed_origins:
    - "https://your-domain.com"
  cors_enabled: true
  csrf_protection: true
```

## Service Management

### Systemd Service (Linux)

Create `/etc/systemd/system/obsidian-os.service`:

```ini
[Unit]
Description=ObsidianOS Self-Optimizing AI System
After=network.target
Wants=network.target

[Service]
Type=simple
User=obsidian
Group=obsidian
WorkingDirectory=/opt/obsidian-os
Environment=PATH=/opt/obsidian-os/.venv/bin
ExecStart=/opt/obsidian-os/.venv/bin/python -m obsidian_os.main
ExecReload=/bin/kill -HUP $MAINPID
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/obsidian-os/data /opt/obsidian-os/logs

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
# Enable and start ObsidianOS service
sudo systemctl daemon-reload
sudo systemctl enable obsidian-os
sudo systemctl start obsidian-os

# Check service status
sudo systemctl status obsidian-os
```

### Windows Service

For Windows installations, use the provided PowerShell script:

```powershell
# Install as Windows service
.\scripts\install-windows-service.ps1

# Start the service
Start-Service -Name "ObsidianOS"
```

## Verification and Testing

### 1. System Health Check

```bash
# Check system status
python -m obsidian_os.diagnostics.health_check

# Verify all components are running
python -m obsidian_os.diagnostics.component_status
```

### 2. Security Validation

```bash
# Run security validation tests
python -m obsidian_os.security.validate_setup

# Test cryptographic integrity
python -m obsidian_os.security.test_crypto
```

### 3. Performance Baseline

```bash
# Run performance benchmarks
python -m obsidian_os.diagnostics.benchmark

# Test adaptive fidelity
python -m obsidian_os.diagnostics.test_fidelity
```

### 4. Web Dashboard Access

1. Open web browser and navigate to `https://localhost:8080`
2. Log in with admin credentials created during setup
3. Verify all system components show as "Running"
4. Check system metrics and performance graphs

## Post-Installation Configuration

### 1. Backup Configuration

```bash
# Create configuration backup
python -m obsidian_os.backup.create_config_backup

# Set up automated backups
python -m obsidian_os.backup.schedule_backups
```

### 2. Monitoring Setup

```bash
# Configure log rotation
sudo logrotate -d /opt/obsidian-os/config/logrotate.conf

# Set up monitoring alerts
python -m obsidian_os.monitoring.setup_alerts
```

### 3. Security Hardening

```bash
# Apply security hardening
python -m obsidian_os.security.harden_system

# Configure intrusion detection
python -m obsidian_os.security.setup_ids
```

## Troubleshooting

### Common Issues

#### Service Won't Start

```bash
# Check logs for errors
journalctl -u obsidian-os -f

# Verify configuration
python -m obsidian_os.diagnostics.validate_config

# Check file permissions
ls -la /opt/obsidian-os/
```

#### Performance Issues

```bash
# Check resource usage
python -m obsidian_os.diagnostics.resource_usage

# Analyze performance bottlenecks
python -m obsidian_os.diagnostics.performance_analysis
```

#### Security Warnings

```bash
# Check security status
python -m obsidian_os.security.security_audit

# Validate cryptographic setup
python -m obsidian_os.security.crypto_validation
```

### Log Locations

- **System Logs**: `/opt/obsidian-os/logs/system.log`
- **Security Logs**: `/opt/obsidian-os/logs/security.log`
- **Performance Logs**: `/opt/obsidian-os/logs/performance.log`
- **Component Logs**: `/opt/obsidian-os/logs/components/`

### Support Resources

- **Documentation**: `/opt/obsidian-os/docs/`
- **Configuration Examples**: `/opt/obsidian-os/config/examples/`
- **Diagnostic Tools**: `/opt/obsidian-os/tools/diagnostics/`

## Next Steps

After successful installation:

1. Review the [Configuration Guide](configuration-guide.md)
2. Read the [Operations Manual](operations-manual.md)
3. Set up monitoring and alerting
4. Configure backup and disaster recovery
5. Plan for system updates and maintenance

For advanced configuration and optimization, refer to the [Advanced Configuration Guide](advanced-configuration.md).
