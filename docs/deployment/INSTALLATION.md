# ObsidianOS Installation Guide

## System Requirements

### Hardware Requirements

- **CPU**: Multi-core processor (8+ cores recommended)
- **RAM**: 16GB minimum, 32GB recommended
- **Storage**: 100GB available space (SSD recommended)
- **Network**: Stable internet connection for initial setup
- **Optional**: Hardware accelerators (NPUs, edge TPUs, specialized cores)

### Software Requirements

- **Operating System**: Linux (Ubuntu 20.04+), macOS (10.15+), Windows 10+
- **Python**: 3.9 or higher
- **Git**: For source code management
- **OpenSSL**: For cryptographic operations

## Pre-Installation Setup

### 1. System Preparation

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y  # Ubuntu/Debian
# brew update && brew upgrade            # macOS
# Windows: Use Windows Update

# Install required system packages
sudo apt install -y python3-dev python3-pip git openssl build-essential
```

### 2. Python Environment Setup

```bash
# Create virtual environment
python3 -m venv obsidian_env
source obsidian_env/bin/activate  # Linux/macOS
# obsidian_env\Scripts\activate     # Windows

# Upgrade pip
pip install --upgrade pip setuptools wheel
```

## Installation Process

### 1. Clone Repository

```bash
git clone https://github.com/your-org/obsidian-os.git
cd obsidian-os
```

### 2. Install Dependencies

```bash
# Install ObsidianOS package in development mode
pip install -e .

# Verify installation
python -c "import obsidian_os; print('Installation successful')"
```

### 3. Initialize System Configuration

```bash
# Create configuration directory
mkdir -p ~/.obsidian_os/config
mkdir -p ~/.obsidian_os/data
mkdir -p ~/.obsidian_os/logs

# Generate initial configuration
python -m obsidian_os.setup.init_config
```

### 4. Generate Cryptographic Keys

```bash
# Initialize cryptographic infrastructure
python -m obsidian_os.security.setup_keys

# This will create:
# - Master key pairs for each component
# - Threshold cryptography shares
# - Initial attestation certificates
```

### 5. Verify Installation

```bash
# Run system health check
python -m obsidian_os.utils.health_check

# Expected output:
# ✓ Configuration files present
# ✓ Cryptographic keys initialized
# ✓ Component dependencies satisfied
# ✓ System ready for startup
```

## Configuration

### 1. System Configuration File

Edit `~/.obsidian_os/config/system.yaml`:

```yaml
# Core system settings
system:
  log_level: INFO
  max_components: 12
  startup_timeout: 300

# Security settings
security:
  key_rotation_interval: 3600 # 1 hour
  consensus_threshold: 0.67 # 2/3 majority
  taint_threshold: 0.3

# Performance settings
performance:
  adaptive_fidelity: true
  cache_size_mb: 1024
  prefetch_enabled: true

# Hardware settings
hardware:
  use_accelerators: true
  max_cpu_cores: 8
  memory_limit_gb: 16
```

### 2. Component Configuration

Edit `~/.obsidian_os/config/components.yaml`:

```yaml
# Super AI configuration
super_ai:
  alpha:
    prediction_depth: 5
    efficiency_target: 0.85
  omega:
    risk_threshold: 0.2
    evolution_rate: 0.1

# Bridger configuration
bridger:
  nodes: 3
  consensus_timeout: 30
  threat_levels:
    low: 0.1
    medium: 0.5
    high: 0.8

# Specialized components
components:
  sentinel:
    monitoring_interval: 1.0
  interpreter:
    context_window: 4096
  architect:
    max_concurrent_tasks: 10
  warden:
    security_level: high
  chronicler:
    retention_days: 90
  umbra:
    learning_rate: 0.01
```

### 3. Network Configuration

Edit `~/.obsidian_os/config/network.yaml`:

```yaml
# Relay network settings
relay_network:
  nodes: 6
  model_size_limit: 10000000 # 10M parameters
  entropy_variation: 0.2

# Communication settings
communication:
  frame_size: 64
  encryption: AES-256-GCM
  compression: true

# Caching configuration
caching:
  l0_size_mb: 64 # In-memory prefetch
  l1_size_mb: 256 # Session cache
  l2_size_gb: 4 # Long-term cache
```

## First Startup

### 1. Start ObsidianOS

```bash
# Start the system
python -m obsidian_os.main

# Or use the startup script
./scripts/start_obsidian.sh
```

### 2. Monitor Startup Process

```bash
# Watch startup logs
tail -f ~/.obsidian_os/logs/system.log

# Check component status
python -m obsidian_os.utils.status
```

### 3. Verify System Health

```bash
# Run comprehensive health check
python -m obsidian_os.utils.health_check --full

# Test basic functionality
python -m obsidian_os.test.basic_interaction
```

## Security Hardening

### 1. File Permissions

```bash
# Secure configuration files
chmod 600 ~/.obsidian_os/config/*.yaml
chmod 700 ~/.obsidian_os/config/

# Secure key files
chmod 600 ~/.obsidian_os/keys/*
chmod 700 ~/.obsidian_os/keys/
```

### 2. Network Security

```bash
# Configure firewall (if needed)
sudo ufw allow from 127.0.0.1 to any port 8080
sudo ufw deny from any to any port 8080
```

### 3. System Monitoring

```bash
# Enable system monitoring
systemctl --user enable obsidian-monitor
systemctl --user start obsidian-monitor
```

## Validation

### 1. Component Tests

```bash
# Test individual components
python -m pytest tests/components/ -v

# Test security systems
python -m pytest tests/security/ -v

# Test integration
python -m pytest tests/integration/ -v
```

### 2. Performance Validation

```bash
# Run performance benchmarks
python -m obsidian_os.benchmarks.performance

# Test adaptive fidelity
python -m obsidian_os.benchmarks.fidelity

# Validate resource optimization
python -m obsidian_os.benchmarks.resources
```

### 3. Security Validation

```bash
# Test consensus mechanisms
python -m obsidian_os.security.test_consensus

# Validate Ten-Minute Covenant
python -m obsidian_os.security.test_covenant

# Test taint detection
python -m obsidian_os.security.test_taint_detection
```

## Troubleshooting Installation Issues

### Common Issues

1. **Python Version Conflicts**

   ```bash
   # Check Python version
   python --version
   # Should be 3.9+
   ```

2. **Missing Dependencies**

   ```bash
   # Reinstall dependencies
   pip install -r requirements.txt --force-reinstall
   ```

3. **Permission Errors**

   ```bash
   # Fix permissions
   sudo chown -R $USER:$USER ~/.obsidian_os/
   ```

4. **Cryptographic Setup Failures**
   ```bash
   # Regenerate keys
   rm -rf ~/.obsidian_os/keys/
   python -m obsidian_os.security.setup_keys --force
   ```

## Next Steps

After successful installation:

1. Review the [Configuration Guide](CONFIGURATION.md)
2. Read the [Operations Manual](OPERATIONS.md)
3. Familiarize yourself with [Troubleshooting Guide](TROUBLESHOOTING.md)
4. Set up monitoring using the [Monitoring Guide](MONITORING.md)
