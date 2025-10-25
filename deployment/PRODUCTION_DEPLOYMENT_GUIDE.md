# Evolutionary ObsidianOS - Production Deployment Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Deployment](#deployment)
5. [Post-Deployment Verification](#post-deployment-verification)
6. [Monitoring Setup](#monitoring-setup)
7. [Security Hardening](#security-hardening)
8. [Backup Configuration](#backup-configuration)
9. [Troubleshooting](#troubleshooting)
10. [Maintenance](#maintenance)

## Prerequisites

### System Requirements

#### Minimum Hardware Requirements

- **CPU**: 16 cores (Intel Xeon or AMD EPYC recommended)
- **RAM**: 64GB DDR4 (128GB recommended for optimal performance)
- **Storage**: 1TB NVMe SSD (2TB recommended)
- **GPU**: NVIDIA RTX 4090 or Tesla V100 (optional but recommended)
- **Network**: 10Gbps network interface

#### Operating System

- **Supported OS**: Ubuntu 22.04 LTS, CentOS 8, RHEL 8+
- **Kernel**: Linux 5.4+ with cgroups v2 support
- **Architecture**: x86_64

#### Software Dependencies

- **Docker**: 24.0+ with Docker Compose v2
- **Python**: 3.11+ (managed via Docker)
- **PostgreSQL**: 15+ (deployed via Docker)
- **Redis**: 7+ (deployed via Docker)
- **Nginx**: 1.24+ (deployed via Docker)

### Network Requirements

#### Ports

- **80/443**: HTTP/HTTPS (Nginx reverse proxy)
- **8080**: Persona interface (internal)
- **8443**: Admin interface (internal)
- **9090**: Prometheus metrics (internal)
- **3000**: Grafana dashboard (internal)
- **5432**: PostgreSQL (internal)
- **6379**: Redis (internal)

#### Firewall Configuration

```bash
# Allow HTTP/HTTPS traffic
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Allow SSH (adjust port as needed)
sudo ufw allow 22/tcp

# Block direct access to internal services
sudo ufw deny 8080/tcp
sudo ufw deny 8443/tcp
sudo ufw deny 9090/tcp
sudo ufw deny 3000/tcp
sudo ufw deny 5432/tcp
sudo ufw deny 6379/tcp

# Enable firewall
sudo ufw enable
```

## Installation

### Step 1: System Preparation

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y curl wget git unzip htop iotop nethogs

# Create obsidian user
sudo useradd -m -s /bin/bash obsidian
sudo usermod -aG docker obsidian

# Create installation directory
sudo mkdir -p /opt/obsidian-os
sudo chown obsidian:obsidian /opt/obsidian-os
```

### Step 2: Docker Installation

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Start and enable Docker
sudo systemctl start docker
sudo systemctl enable docker

# Add obsidian user to docker group
sudo usermod -aG docker obsidian
```

### Step 3: Download ObsidianOS

```bash
# Switch to obsidian user
sudo su - obsidian

# Clone repository (or download release package)
cd /opt/obsidian-os
git clone https://github.com/your-org/evolutionary-obsidian-os.git .

# Or download and extract release package
# wget https://releases.example.com/obsidian-os-v1.0.0.tar.gz
# tar -xzf obsidian-os-v1.0.0.tar.gz --strip-components=1
```

### Step 4: Directory Structure Setup

```bash
# Create required directories
mkdir -p /opt/obsidian-os/{data,logs,backups,models,config/ssl}
mkdir -p /opt/obsidian-os/data/{postgres,redis,prometheus,grafana,alertmanager}

# Set proper permissions
chmod 755 /opt/obsidian-os/data
chmod 700 /opt/obsidian-os/config/ssl
chmod 755 /opt/obsidian-os/logs
chmod 755 /opt/obsidian-os/backups
```

## Configuration

### Step 1: Environment Variables

Create the main environment file:

```bash
# Create .env file
cat > /opt/obsidian-os/.env << 'EOF'
# Database Configuration
DB_PASSWORD=your_secure_database_password_here

# Redis Configuration
REDIS_PASSWORD=your_secure_redis_password_here

# Application Security
SECRET_KEY=your_secret_key_64_characters_long_random_string_here_change_this
JWT_SECRET=your_jwt_secret_32_characters_long_random_string_here

# Monitoring
GRAFANA_PASSWORD=your_secure_grafana_password_here

# Optional: External integrations
SLACK_WEBHOOK=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
PAGERDUTY_KEY=your_pagerduty_integration_key_here

# Optional: Remote backup
REMOTE_BACKUP_URL=s3://your-backup-bucket/obsidian-os
REMOTE_BACKUP_KEY=your_backup_encryption_key_here
EOF

# Secure the environment file
chmod 600 /opt/obsidian-os/.env
```

### Step 2: SSL Certificate Generation

```bash
# Generate self-signed certificates (for testing)
cd /opt/obsidian-os/config/ssl

# Generate CA private key
openssl genrsa -out ca-key.pem 4096

# Generate CA certificate
openssl req -new -x509 -days 365 -key ca-key.pem -sha256 -out ca.pem -subj "/C=US/ST=CA/L=San Francisco/O=ObsidianOS/CN=ObsidianOS CA"

# Generate server private key
openssl genrsa -out key.pem 4096

# Generate certificate signing request
openssl req -subj "/C=US/ST=CA/L=San Francisco/O=ObsidianOS/CN=localhost" -sha256 -new -key key.pem -out server.csr

# Generate server certificate
echo subjectAltName = DNS:localhost,IP:127.0.0.1,IP:$(hostname -I | awk '{print $1}') >> extfile.cnf
echo extendedKeyUsage = serverAuth >> extfile.cnf
openssl x509 -req -days 365 -in server.csr -CA ca.pem -CAkey ca-key.pem -out cert.pem -extfile extfile.cnf -CAcreateserial

# Clean up
rm server.csr extfile.cnf

# Set proper permissions
chmod 400 ca-key.pem key.pem
chmod 444 ca.pem cert.pem
```

**Note**: For production, use certificates from a trusted CA like Let's Encrypt:

```bash
# Install certbot
sudo apt install certbot

# Generate Let's Encrypt certificate
sudo certbot certonly --standalone -d your-domain.com

# Copy certificates to ObsidianOS directory
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem /opt/obsidian-os/config/ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem /opt/obsidian-os/config/ssl/key.pem
sudo chown obsidian:obsidian /opt/obsidian-os/config/ssl/*.pem
```

### Step 3: Configuration Files

Copy and customize configuration templates:

```bash
# Copy production configuration
cp deployment/config_templates/prod.yml config/production.yml

# Copy other configuration files
cp -r deployment/config_templates/* config/

# Customize configuration as needed
nano config/production.yml
```

### Step 4: Model Preparation

```bash
# Create models directory structure
mkdir -p models/{alpha,omega,specialized}

# Download pre-trained models (adjust URLs as needed)
cd models

# Download Super AI Alpha model
wget -O alpha/model.bin https://releases.example.com/models/super-ai-alpha-v1.0.bin
wget -O alpha/config.json https://releases.example.com/models/super-ai-alpha-v1.0-config.json

# Download Super AI Omega model
wget -O omega/model.bin https://releases.example.com/models/super-ai-omega-v1.0.bin
wget -O omega/config.json https://releases.example.com/models/super-ai-omega-v1.0-config.json

# Download specialized component models
for component in sentinel interpreter architect warden chronicler umbra; do
    mkdir -p specialized/$component
    wget -O specialized/$component/model.bin https://releases.example.com/models/$component-v1.0.bin
    wget -O specialized/$component/config.json https://releases.example.com/models/$component-v1.0-config.json
done

# Verify model integrity
find models -name "*.bin" -exec sha256sum {} \; > models/checksums.txt
```

## Deployment

### Step 1: Pre-deployment Validation

```bash
# Validate configuration files
docker-compose -f deployment/docker-compose.prod.yml config

# Check system resources
free -h
df -h
lscpu

# Verify Docker installation
docker --version
docker-compose --version
```

### Step 2: Initial Deployment

```bash
# Navigate to deployment directory
cd /opt/obsidian-os

# Pull required Docker images
docker-compose -f deployment/docker-compose.prod.yml pull

# Start infrastructure services first
docker-compose -f deployment/docker-compose.prod.yml up -d postgres redis

# Wait for services to be ready
sleep 30

# Initialize database
docker-compose -f deployment/docker-compose.prod.yml exec postgres psql -U obsidian -d obsidian_os -c "SELECT version();"

# Start monitoring services
docker-compose -f deployment/docker-compose.prod.yml up -d prometheus grafana alertmanager node-exporter

# Start main application
docker-compose -f deployment/docker-compose.prod.yml up -d obsidian-core

# Start reverse proxy
docker-compose -f deployment/docker-compose.prod.yml up -d nginx

# Verify all services are running
docker-compose -f deployment/docker-compose.prod.yml ps
```

### Step 3: Service Verification

```bash
# Check service health
./deployment/scripts/health_check.sh --comprehensive

# Test HTTP endpoints
curl -k https://localhost/health
curl -k https://localhost/api/v1/status

# Check logs for errors
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | tail -50
```

## Post-Deployment Verification

### Step 1: System Health Checks

```bash
# Run comprehensive health check
./deployment/scripts/health_check.sh --comprehensive

# Check AI component status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.utils.component_health --all

# Verify consensus mechanism
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.security.consensus_status

# Check Ten-Minute Covenant protocol
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.security.covenant_status
```

### Step 2: Performance Validation

```bash
# Run performance benchmarks
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.benchmarks.performance_test

# Check adaptive fidelity system
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.core.adaptive_fidelity --test

# Validate caching system
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.utils.cache_test
```

### Step 3: Security Validation

```bash
# Run security tests
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.security.security_test

# Check cryptographic attestation
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.security.attestation_test

# Verify taint detection system
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core python -m obsidian_os.security.taint_test
```

## Monitoring Setup

### Step 1: Grafana Dashboard Configuration

```bash
# Access Grafana (default: admin/admin, change on first login)
# URL: http://localhost:3000

# Import pre-configured dashboards
curl -X POST \
  http://admin:${GRAFANA_PASSWORD}@localhost:3000/api/dashboards/db \
  -H 'Content-Type: application/json' \
  -d @deployment/grafana/dashboards/obsidian-overview.json

# Configure data sources
curl -X POST \
  http://admin:${GRAFANA_PASSWORD}@localhost:3000/api/datasources \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Prometheus",
    "type": "prometheus",
    "url": "http://prometheus:9090",
    "access": "proxy",
    "isDefault": true
  }'
```

### Step 2: Alert Configuration

```bash
# Configure Alertmanager
cat > config/alertmanager/alertmanager.yml << 'EOF'
global:
  smtp_smarthost: 'localhost:587'
  smtp_from: 'alerts@your-domain.com'

route:
  group_by: ['alertname']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'web.hook'

receivers:
- name: 'web.hook'
  email_configs:
  - to: 'admin@your-domain.com'
    subject: 'ObsidianOS Alert: {{ .GroupLabels.alertname }}'
    body: |
      {{ range .Alerts }}
      Alert: {{ .Annotations.summary }}
      Description: {{ .Annotations.description }}
      {{ end }}
EOF

# Restart Alertmanager
docker-compose -f deployment/docker-compose.prod.yml restart alertmanager
```

## Security Hardening

### Step 1: Network Security

```bash
# Configure iptables rules
sudo iptables -A INPUT -i lo -j ACCEPT
sudo iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 22 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 80 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 443 -j ACCEPT
sudo iptables -A INPUT -j DROP

# Save iptables rules
sudo iptables-save > /etc/iptables/rules.v4
```

### Step 2: Container Security

```bash
# Enable Docker security features
echo '{"userns-remap": "default", "live-restore": true}' | sudo tee /etc/docker/daemon.json

# Restart Docker
sudo systemctl restart docker

# Run security scan on containers
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy image obsidian-core:latest
```

### Step 3: File System Security

```bash
# Set up file system permissions
sudo chmod 700 /opt/obsidian-os/config
sudo chmod 600 /opt/obsidian-os/.env
sudo chmod 600 /opt/obsidian-os/config/ssl/*

# Enable file system auditing
sudo auditctl -w /opt/obsidian-os/config -p wa -k obsidian_config
sudo auditctl -w /opt/obsidian-os/data -p wa -k obsidian_data
```

## Backup Configuration

### Step 1: Automated Backup Setup

```bash
# Make backup script executable
chmod +x deployment/scripts/backup.sh

# Create backup cron job
crontab -e
# Add the following lines:
# Daily incremental backup at 2 AM
0 2 * * * /opt/obsidian-os/deployment/scripts/backup.sh --type incremental
# Weekly full backup on Sunday at 1 AM
0 1 * * 0 /opt/obsidian-os/deployment/scripts/backup.sh --type full
```

### Step 2: Backup Verification

```bash
# Test backup functionality
./deployment/scripts/backup.sh --type config

# Verify backup integrity
ls -la /opt/obsidian-os/backups/

# Test restore functionality (in test environment only)
# ./deployment/scripts/restore.sh /opt/obsidian-os/backups/latest_backup.tar.gz
```

## Troubleshooting

See the separate [TROUBLESHOOTING_GUIDE.md](TROUBLESHOOTING_GUIDE.md) for detailed troubleshooting procedures.

## Maintenance

### Daily Tasks

- Monitor system health via Grafana dashboards
- Check backup completion status
- Review security alerts and logs
- Monitor resource utilization

### Weekly Tasks

- Review performance metrics and trends
- Update security patches (if available)
- Verify backup integrity
- Check disk space and cleanup old logs

### Monthly Tasks

- Review and rotate SSL certificates
- Update system packages
- Performance optimization review
- Security audit and compliance check

### Quarterly Tasks

- Full system backup and disaster recovery test
- Capacity planning review
- Security penetration testing
- Documentation updates

## Support and Documentation

- **System Logs**: `/opt/obsidian-os/logs/`
- **Container Logs**: `docker-compose logs <service>`
- **Health Checks**: `./deployment/scripts/health_check.sh`
- **Monitoring**: Grafana dashboard at `http://localhost:3000`
- **Metrics**: Prometheus at `http://localhost:9090`

For additional support, consult the operational runbooks and troubleshooting guides in this deployment package.
