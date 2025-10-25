# Evolutionary ObsidianOS Production Deployment Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation Procedures](#installation-procedures)
3. [Configuration](#configuration)
4. [Security Setup](#security-setup)
5. [System Initialization](#system-initialization)
6. [Operational Runbooks](#operational-runbooks)
7. [Troubleshooting Guide](#troubleshooting-guide)
8. [Monitoring and Maintenance](#monitoring-and-maintenance)
9. [Backup and Recovery](#backup-and-recovery)
10. [Performance Tuning](#performance-tuning)

## Prerequisites

### Hardware Requirements

#### Minimum Requirements

- **CPU**: 8 cores (x86_64 or ARM64)
- **RAM**: 32 GB
- **Storage**: 500 GB SSD
- **Network**: 1 Gbps connection

#### Recommended Requirements

- **CPU**: 16+ cores with hardware accelerators (NPU/TPU preferred)
- **RAM**: 64+ GB
- **Storage**: 1+ TB NVMe SSD with encryption support
- **Network**: 10 Gbps connection with redundancy
- **Hardware Security Module (HSM)**: For cryptographic operations

#### Supported Hardware Accelerators

- NVIDIA GPUs with CUDA support
- Intel Neural Processing Units (NPUs)
- Google Edge TPUs
- AMD ROCm compatible devices

### Software Requirements

#### Operating System

- **Linux**: Ubuntu 22.04 LTS, RHEL 9, or CentOS Stream 9
- **Container Runtime**: Docker 24.0+ or Podman 4.0+
- **Orchestration**: Kubernetes 1.28+ (optional but recommended)

#### Dependencies

- **Python**: 3.11+
- **Node.js**: 18+ (for monitoring dashboard)
- **Database**: PostgreSQL 15+ or MongoDB 6.0+
- **Message Queue**: Redis 7.0+ or RabbitMQ 3.12+
- **Monitoring**: Prometheus 2.45+, Grafana 10.0+

### Network Requirements

#### Ports

- **8080**: Persona interface (HTTPS)
- **8443**: Administrative interface (HTTPS)
- **9090**: Prometheus metrics
- **3000**: Grafana dashboard
- **6379**: Redis (internal)
- **5432**: PostgreSQL (internal)

#### Security

- TLS 1.3 for all external communications
- Internal network isolation for AI components
- Firewall rules for component isolation

## Installation Procedures

### Step 1: System Preparation

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y python3.11 python3.11-venv python3-pip \
    docker.io docker-compose-plugin \
    postgresql-client redis-tools \
    htop iotop nethogs \
    fail2ban ufw

# Create obsidian user
sudo useradd -m -s /bin/bash obsidian
sudo usermod -aG docker obsidian

# Create directory structure
sudo mkdir -p /opt/obsidian-os/{config,data,logs,backups}
sudo chown -R obsidian:obsidian /opt/obsidian-os
```

### Step 2: Download and Install ObsidianOS

```bash
# Switch to obsidian user
sudo su - obsidian

# Clone repository
cd /opt/obsidian-os
git clone https://github.com/your-org/evolutionary-obsidian-os.git src
cd src

# Create virtual environment
python3.11 -m venv /opt/obsidian-os/venv
source /opt/obsidian-os/venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -e .
pip install -r requirements-prod.txt
```

### Step 3: Database Setup

```bash
# PostgreSQL setup
sudo -u postgres createuser obsidian
sudo -u postgres createdb obsidian_os -O obsidian
sudo -u postgres psql -c "ALTER USER obsidian PASSWORD 'secure_password';"

# Initialize database schema
cd /opt/obsidian-os/src
python -m obsidian_os.utils.db_init --config /opt/obsidian-os/config/production.yml
```

### Step 4: Container Deployment (Recommended)

```bash
# Copy deployment files
cp deployment/docker-compose.prod.yml /opt/obsidian-os/
cp deployment/nginx.conf /opt/obsidian-os/config/

# Start services
cd /opt/obsidian-os
docker-compose -f docker-compose.prod.yml up -d
```

## Configuration

### Core System Configuration

Create `/opt/obsidian-os/config/production.yml`:

```yaml
# Core system settings
system:
  environment: production
  debug: false
  log_level: INFO
  data_dir: /opt/obsidian-os/data
  backup_dir: /opt/obsidian-os/backups

# Database configuration
database:
  type: postgresql
  host: localhost
  port: 5432
  name: obsidian_os
  user: obsidian
  password: ${DB_PASSWORD}
  pool_size: 20
  max_overflow: 30

# Security settings
security:
  secret_key: ${SECRET_KEY}
  jwt_expiry: 3600
  max_login_attempts: 5
  session_timeout: 1800

# AI Component configuration
ai_components:
  super_ai_alpha:
    model_path: /opt/obsidian-os/models/alpha
    max_memory: 8GB
    gpu_allocation: 0.3

  super_ai_omega:
    model_path: /opt/obsidian-os/models/omega
    max_memory: 8GB
    gpu_allocation: 0.3

  bridger:
    consensus_nodes: 3
    consensus_threshold: 2
    threat_assessment_interval: 30

# Performance settings
performance:
  adaptive_fidelity:
    enabled: true
    min_confidence: 0.85
    max_latency_ms: 500

  caching:
    l0_size: 1GB
    l1_size: 4GB
    l2_size: 16GB
    ttl_seconds: 3600

  resource_management:
    cpu_limit: 80
    memory_limit: 90
    gpu_memory_limit: 85

# Monitoring configuration
monitoring:
  prometheus:
    enabled: true
    port: 9090
    scrape_interval: 15s

  grafana:
    enabled: true
    port: 3000
    admin_password: ${GRAFANA_PASSWORD}

  alerting:
    email_notifications: true
    slack_webhook: ${SLACK_WEBHOOK}
    pagerduty_key: ${PAGERDUTY_KEY}

# Ten-Minute Covenant settings
covenant:
  enabled: true
  deliberation_timeout: 600 # 10 minutes
  require_external_auth: true
  taint_threshold: 0.7
  recovery_mode: golden_image
```

### Environment Variables

Create `/opt/obsidian-os/.env`:

```bash
# Database
DB_PASSWORD=your_secure_db_password

# Security
SECRET_KEY=your_256_bit_secret_key
JWT_SECRET=your_jwt_secret_key

# External services
SLACK_WEBHOOK=https://hooks.slack.com/your/webhook
PAGERDUTY_KEY=your_pagerduty_integration_key
GRAFANA_PASSWORD=your_grafana_admin_password

# Hardware acceleration
CUDA_VISIBLE_DEVICES=0,1
NVIDIA_DRIVER_CAPABILITIES=compute,utility

# Logging
LOG_LEVEL=INFO
SENTRY_DSN=your_sentry_dsn_for_error_tracking
```

## Security Setup

### Cryptographic Key Generation

```bash
# Generate system keys
cd /opt/obsidian-os/src
python -m obsidian_os.security.key_generator \
    --output /opt/obsidian-os/config/keys \
    --type production

# Set proper permissions
chmod 600 /opt/obsidian-os/config/keys/*
chown obsidian:obsidian /opt/obsidian-os/config/keys/*
```

### Firewall Configuration

```bash
# Configure UFW
sudo ufw default deny incoming
sudo ufw default allow outgoing

# Allow SSH (adjust port as needed)
sudo ufw allow 22/tcp

# Allow ObsidianOS ports
sudo ufw allow 8080/tcp  # Persona interface
sudo ufw allow 8443/tcp  # Admin interface

# Allow monitoring (restrict to monitoring network)
sudo ufw allow from 10.0.0.0/8 to any port 9090
sudo ufw allow from 10.0.0.0/8 to any port 3000

# Enable firewall
sudo ufw enable
```

### SSL/TLS Certificate Setup

```bash
# Using Let's Encrypt (recommended)
sudo apt install certbot python3-certbot-nginx

# Generate certificates
sudo certbot certonly --standalone \
    -d your-obsidian-domain.com \
    -d admin.your-obsidian-domain.com

# Copy certificates to ObsidianOS config
sudo cp /etc/letsencrypt/live/your-obsidian-domain.com/fullchain.pem \
    /opt/obsidian-os/config/ssl/
sudo cp /etc/letsencrypt/live/your-obsidian-domain.com/privkey.pem \
    /opt/obsidian-os/config/ssl/
sudo chown obsidian:obsidian /opt/obsidian-os/config/ssl/*
```

## System Initialization

### Initial Startup Sequence

```bash
# Start as obsidian user
sudo su - obsidian
cd /opt/obsidian-os/src
source /opt/obsidian-os/venv/bin/activate

# Initialize system
python -m obsidian_os.core.system_init \
    --config /opt/obsidian-os/config/production.yml \
    --verify-integrity

# Start core services
python -m obsidian_os.core.service_manager start --all

# Verify system health
python -m obsidian_os.utils.health_check --comprehensive
```

### Service Management

Create systemd service files:

```bash
# Create service file
sudo tee /etc/systemd/system/obsidian-os.service > /dev/null <<EOF
[Unit]
Description=Evolutionary ObsidianOS
After=network.target postgresql.service redis.service
Requires=postgresql.service redis.service

[Service]
Type=forking
User=obsidian
Group=obsidian
WorkingDirectory=/opt/obsidian-os/src
Environment=PATH=/opt/obsidian-os/venv/bin
ExecStart=/opt/obsidian-os/venv/bin/python -m obsidian_os.main --daemon
ExecReload=/bin/kill -HUP $MAINPID
ExecStop=/bin/kill -TERM $MAINPID
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable obsidian-os
sudo systemctl start obsidian-os
```

## Operational Runbooks

### Daily Operations

#### System Health Check

```bash
#!/bin/bash
# Daily health check script
# Save as: /opt/obsidian-os/scripts/daily_health_check.sh

echo "=== ObsidianOS Daily Health Check $(date) ==="

# Check system status
systemctl is-active obsidian-os
if [ $? -ne 0 ]; then
    echo "ERROR: ObsidianOS service is not running"
    exit 1
fi

# Check component health
python -m obsidian_os.utils.health_check --components all

# Check resource usage
echo "=== Resource Usage ==="
df -h /opt/obsidian-os
free -h
nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv

# Check logs for errors
echo "=== Recent Errors ==="
journalctl -u obsidian-os --since "24 hours ago" --priority=err

# Check consensus status
echo "=== Bridger Consensus Status ==="
python -m obsidian_os.security.consensus_status

echo "=== Health Check Complete ==="
```

#### Performance Monitoring

```bash
#!/bin/bash
# Performance monitoring script
# Save as: /opt/obsidian-os/scripts/performance_monitor.sh

# Collect metrics
python -m obsidian_os.monitoring.collect_metrics \
    --output /opt/obsidian-os/logs/metrics/$(date +%Y%m%d).json

# Check for performance degradation
python -m obsidian_os.monitoring.performance_analysis \
    --threshold-file /opt/obsidian-os/config/performance_thresholds.yml \
    --alert-on-degradation

# Generate daily performance report
python -m obsidian_os.reporting.daily_performance \
    --output /opt/obsidian-os/reports/performance_$(date +%Y%m%d).html
```

### Weekly Operations

#### System Maintenance

```bash
#!/bin/bash
# Weekly maintenance script
# Save as: /opt/obsidian-os/scripts/weekly_maintenance.sh

echo "=== Weekly Maintenance $(date) ==="

# Rotate logs
sudo logrotate /etc/logrotate.d/obsidian-os

# Clean old cache files
python -m obsidian_os.utils.cache_cleanup --age-days 7

# Update security signatures
python -m obsidian_os.security.update_signatures

# Backup configuration
tar -czf /opt/obsidian-os/backups/config_backup_$(date +%Y%m%d).tar.gz \
    /opt/obsidian-os/config/

# Check for system updates
python -m obsidian_os.evolution.check_updates --security-only

# Generate weekly report
python -m obsidian_os.reporting.weekly_summary \
    --output /opt/obsidian-os/reports/weekly_$(date +%Y%m%d).html

echo "=== Weekly Maintenance Complete ==="
```

### Emergency Procedures

#### System Recovery

```bash
#!/bin/bash
# Emergency recovery script
# Save as: /opt/obsidian-os/scripts/emergency_recovery.sh

echo "=== EMERGENCY RECOVERY INITIATED ==="

# Stop all services
systemctl stop obsidian-os

# Check system integrity
python -m obsidian_os.security.integrity_check --full

# If integrity check fails, restore from golden image
if [ $? -ne 0 ]; then
    echo "Integrity check failed. Restoring from golden image..."
    python -m obsidian_os.recovery.restore_golden_image \
        --backup-current \
        --verify-restore
fi

# Restart in safe mode
python -m obsidian_os.core.safe_mode_start

# Verify recovery
python -m obsidian_os.utils.health_check --comprehensive

echo "=== RECOVERY COMPLETE ==="
```

#### Component Isolation

```bash
#!/bin/bash
# Component isolation script for security incidents
# Usage: ./isolate_component.sh <component_name>

COMPONENT=$1
if [ -z "$COMPONENT" ]; then
    echo "Usage: $0 <component_name>"
    exit 1
fi

echo "=== ISOLATING COMPONENT: $COMPONENT ==="

# Quarantine component
python -m obsidian_os.security.quarantine_component \
    --component $COMPONENT \
    --reason "Manual isolation" \
    --preserve-state

# Update firewall rules
python -m obsidian_os.security.update_isolation_rules \
    --component $COMPONENT \
    --action isolate

# Notify administrators
python -m obsidian_os.alerting.send_alert \
    --type security \
    --message "Component $COMPONENT has been isolated" \
    --severity high

echo "=== COMPONENT ISOLATED ==="
```

## Troubleshooting Guide

### Common Issues and Solutions

#### Issue: Service Won't Start

**Symptoms:**

- `systemctl start obsidian-os` fails
- Error in logs: "Failed to initialize core components"

**Diagnosis:**

```bash
# Check service status
systemctl status obsidian-os

# Check logs
journalctl -u obsidian-os --lines=50

# Check configuration
python -m obsidian_os.utils.config_validator \
    --config /opt/obsidian-os/config/production.yml
```

**Solutions:**

1. **Configuration Error:**

   ```bash
   # Validate and fix configuration
   python -m obsidian_os.utils.config_fixer \
       --config /opt/obsidian-os/config/production.yml \
       --auto-fix
   ```

2. **Database Connection:**

   ```bash
   # Test database connection
   python -m obsidian_os.utils.db_test \
       --config /opt/obsidian-os/config/production.yml

   # Reset database if needed
   python -m obsidian_os.utils.db_reset --confirm
   ```

3. **Permission Issues:**
   ```bash
   # Fix permissions
   sudo chown -R obsidian:obsidian /opt/obsidian-os
   sudo chmod -R 755 /opt/obsidian-os
   sudo chmod 600 /opt/obsidian-os/config/keys/*
   ```

#### Issue: High Memory Usage

**Symptoms:**

- System becomes unresponsive
- Out of memory errors in logs
- Swap usage increases dramatically

**Diagnosis:**

```bash
# Check memory usage by component
python -m obsidian_os.monitoring.memory_analysis

# Check for memory leaks
python -m obsidian_os.utils.memory_profiler --duration 300

# Check cache sizes
python -m obsidian_os.utils.cache_stats
```

**Solutions:**

1. **Adjust Cache Sizes:**

   ```yaml
   # In production.yml
   performance:
     caching:
       l0_size: 512MB # Reduce from 1GB
       l1_size: 2GB # Reduce from 4GB
       l2_size: 8GB # Reduce from 16GB
   ```

2. **Enable Memory Limits:**

   ```yaml
   # In production.yml
   ai_components:
     super_ai_alpha:
       max_memory: 4GB # Reduce from 8GB
     super_ai_omega:
       max_memory: 4GB # Reduce from 8GB
   ```

3. **Restart Components:**
   ```bash
   python -m obsidian_os.core.component_manager restart \
       --component super_ai_alpha \
       --graceful
   ```

#### Issue: Consensus Failures

**Symptoms:**

- Bridger consensus timeouts
- "Byzantine fault detected" errors
- System enters safe mode

**Diagnosis:**

```bash
# Check consensus status
python -m obsidian_os.security.consensus_diagnostics

# Check network connectivity between nodes
python -m obsidian_os.utils.network_test --consensus-nodes

# Check for tainted components
python -m obsidian_os.security.taint_analysis
```

**Solutions:**

1. **Network Issues:**

   ```bash
   # Check firewall rules
   sudo ufw status verbose

   # Test inter-node communication
   python -m obsidian_os.security.test_consensus_network
   ```

2. **Component Corruption:**

   ```bash
   # Identify and isolate tainted components
   python -m obsidian_os.security.isolate_tainted_components

   # Restore from clean state
   python -m obsidian_os.recovery.restore_component \
       --component <tainted_component> \
       --from-golden-image
   ```

#### Issue: Performance Degradation

**Symptoms:**

- Increased response times
- High CPU/GPU usage
- Reduced throughput

**Diagnosis:**

```bash
# Performance profiling
python -m obsidian_os.monitoring.performance_profiler \
    --duration 600 --detailed

# Check model drift
python -m obsidian_os.evolution.drift_analysis

# Analyze bottlenecks
python -m obsidian_os.utils.bottleneck_analyzer
```

**Solutions:**

1. **Model Optimization:**

   ```bash
   # Trigger model optimization
   python -m obsidian_os.evolution.optimize_models \
       --target-latency 200ms

   # Reset to baseline if needed
   python -m obsidian_os.evolution.rollback_to_baseline
   ```

2. **Resource Reallocation:**
   ```bash
   # Rebalance resources
   python -m obsidian_os.core.resource_rebalancer \
       --auto-optimize
   ```

### Log Analysis

#### Key Log Locations

- **System Logs:** `/opt/obsidian-os/logs/system.log`
- **Component Logs:** `/opt/obsidian-os/logs/components/`
- **Security Logs:** `/opt/obsidian-os/logs/security/`
- **Performance Logs:** `/opt/obsidian-os/logs/performance/`

#### Log Analysis Commands

```bash
# Search for errors in the last hour
grep -i error /opt/obsidian-os/logs/system.log | tail -100

# Analyze consensus issues
python -m obsidian_os.utils.log_analyzer \
    --pattern "consensus|byzantine|taint" \
    --since "1 hour ago"

# Performance trend analysis
python -m obsidian_os.monitoring.log_performance_trends \
    --timerange "24h" \
    --output /tmp/performance_trends.html
```

## Monitoring and Maintenance

### Prometheus Metrics

Key metrics to monitor:

```yaml
# Prometheus alerts configuration
groups:
  - name: obsidian_os_alerts
    rules:
      - alert: HighMemoryUsage
        expr: obsidian_memory_usage_percent > 90
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage detected"

      - alert: ConsensusFailure
        expr: obsidian_consensus_failures_total > 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Consensus failure detected"

      - alert: ComponentTainted
        expr: obsidian_tainted_components > 0
        for: 0s
        labels:
          severity: critical
        annotations:
          summary: "Tainted component detected"

      - alert: PerformanceDegradation
        expr: obsidian_response_time_p95 > 1000
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Performance degradation detected"
```

### Grafana Dashboards

Import the provided dashboard configurations:

```bash
# Import ObsidianOS dashboards
curl -X POST \
    -H "Content-Type: application/json" \
    -d @/opt/obsidian-os/config/grafana/obsidian_dashboard.json \
    http://admin:${GRAFANA_PASSWORD}@localhost:3000/api/dashboards/db
```

### Automated Maintenance

Set up cron jobs for automated maintenance:

```bash
# Add to obsidian user's crontab
crontab -e

# Daily health check at 6 AM
0 6 * * * /opt/obsidian-os/scripts/daily_health_check.sh >> /opt/obsidian-os/logs/health_check.log 2>&1

# Weekly maintenance on Sundays at 2 AM
0 2 * * 0 /opt/obsidian-os/scripts/weekly_maintenance.sh >> /opt/obsidian-os/logs/maintenance.log 2>&1

# Performance monitoring every 15 minutes
*/15 * * * * /opt/obsidian-os/scripts/performance_monitor.sh

# Backup every 4 hours
0 */4 * * * /opt/obsidian-os/scripts/backup.sh
```

## Backup and Recovery

### Automated Backup Strategy

```bash
#!/bin/bash
# Comprehensive backup script
# Save as: /opt/obsidian-os/scripts/backup.sh

BACKUP_DIR="/opt/obsidian-os/backups"
DATE=$(date +%Y%m%d_%H%M%S)

echo "=== Starting backup at $(date) ==="

# Create backup directory
mkdir -p $BACKUP_DIR/$DATE

# Backup configuration
tar -czf $BACKUP_DIR/$DATE/config.tar.gz /opt/obsidian-os/config/

# Backup database
pg_dump obsidian_os > $BACKUP_DIR/$DATE/database.sql

# Backup AI models
python -m obsidian_os.utils.model_backup \
    --output $BACKUP_DIR/$DATE/models.tar.gz

# Backup system state
python -m obsidian_os.utils.state_backup \
    --output $BACKUP_DIR/$DATE/system_state.json

# Create golden image snapshot
python -m obsidian_os.recovery.create_golden_snapshot \
    --output $BACKUP_DIR/$DATE/golden_image.snapshot

# Cleanup old backups (keep 30 days)
find $BACKUP_DIR -type d -mtime +30 -exec rm -rf {} \;

echo "=== Backup complete at $(date) ==="
```

### Recovery Procedures

#### Full System Recovery

```bash
#!/bin/bash
# Full system recovery from backup
# Usage: ./restore_system.sh <backup_date>

BACKUP_DATE=$1
BACKUP_DIR="/opt/obsidian-os/backups/$BACKUP_DATE"

if [ ! -d "$BACKUP_DIR" ]; then
    echo "Backup directory not found: $BACKUP_DIR"
    exit 1
fi

echo "=== Starting system recovery from $BACKUP_DATE ==="

# Stop services
systemctl stop obsidian-os

# Restore configuration
tar -xzf $BACKUP_DIR/config.tar.gz -C /

# Restore database
dropdb obsidian_os
createdb obsidian_os
psql obsidian_os < $BACKUP_DIR/database.sql

# Restore models
python -m obsidian_os.utils.model_restore \
    --input $BACKUP_DIR/models.tar.gz

# Restore system state
python -m obsidian_os.utils.state_restore \
    --input $BACKUP_DIR/system_state.json

# Verify integrity
python -m obsidian_os.security.integrity_check --full

# Start services
systemctl start obsidian-os

echo "=== Recovery complete ==="
```

## Performance Tuning

### Hardware Optimization

#### GPU Configuration

```bash
# NVIDIA GPU optimization
nvidia-smi -pm 1  # Enable persistence mode
nvidia-smi -ac 877,1380  # Set memory and graphics clocks

# Configure GPU memory allocation
export CUDA_VISIBLE_DEVICES=0,1
export CUDA_MPS_PIPE_DIRECTORY=/tmp/nvidia-mps
export CUDA_MPS_LOG_DIRECTORY=/tmp/nvidia-log
```

#### CPU Optimization

```bash
# Set CPU governor to performance
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Configure NUMA topology
numactl --hardware
# Bind ObsidianOS to specific NUMA nodes if needed
numactl --cpunodebind=0 --membind=0 systemctl start obsidian-os
```

### Software Optimization

#### Model Optimization

```yaml
# In production.yml - Adaptive fidelity tuning
performance:
  adaptive_fidelity:
    confidence_thresholds:
      low_priority: 0.7
      normal_priority: 0.85
      high_priority: 0.95

    early_exit_layers:
      - 4 # Exit after 4 layers for simple queries
      - 8 # Exit after 8 layers for medium complexity
      - 12 # Exit after 12 layers for complex queries

    quantization:
      default: int8
      high_accuracy: fp16
      maximum_accuracy: fp32
```

#### Cache Optimization

```yaml
# Cache tuning based on workload
performance:
  caching:
    prefetch_strategies:
      - user_pattern_based
      - temporal_locality
      - semantic_similarity

    eviction_policy: lru_with_frequency
    compression: lz4
    encryption: aes256_gcm
```

### Monitoring Performance Improvements

```bash
# Before/after performance comparison
python -m obsidian_os.monitoring.performance_comparison \
    --baseline /opt/obsidian-os/baselines/initial_deployment.json \
    --current-metrics \
    --output /tmp/performance_improvement.html

# Continuous performance tracking
python -m obsidian_os.monitoring.performance_tracker \
    --track-improvements \
    --alert-on-regression
```

---

## Support and Maintenance Contacts

### Emergency Contacts

- **System Administrator**: admin@your-org.com
- **Security Team**: security@your-org.com
- **On-call Engineer**: +1-555-OBSIDIAN

### Documentation Updates

This guide should be updated whenever:

- System configuration changes
- New components are added
- Security procedures are modified
- Performance optimizations are implemented

### Version Information

- **Guide Version**: 1.0
- **ObsidianOS Version**: Compatible with v1.0+
- **Last Updated**: $(date)
- **Next Review Date**: $(date -d "+3 months")

---

_For additional support, consult the ObsidianOS documentation at docs.obsidian-os.org or contact the development team._
