# ObsidianOS Production Deployment Guide

## Overview

This directory contains all the necessary configuration files and scripts for deploying ObsidianOS in production environments.

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- OpenSSL for certificate generation
- PowerShell (Windows) or Bash (Linux/macOS)

### Deployment

1. **Configure environment variables** (optional):

   ```bash
   export REDIS_PASSWORD="your_secure_password"
   export GRAFANA_PASSWORD="your_grafana_password"
   ```

2. **Deploy the system**:

   ```bash
   # Linux/macOS
   ./scripts/deploy.sh production

   # Windows PowerShell
   .\scripts\deploy.ps1 -Environment production
   ```

3. **Access the services**:
   - ObsidianOS API: https://localhost
   - Grafana Dashboard: http://localhost:3000
   - Prometheus Metrics: http://localhost:9091

## Architecture

### Services

- **obsidian-os**: Main AI operating system
- **redis**: Caching and session management
- **prometheus**: Metrics collection
- **grafana**: Visualization and dashboards
- **nginx**: Load balancer and reverse proxy

### Network Architecture

```
Internet → Nginx (80/443) → ObsidianOS (8080/8443)
                         ↓
                    Redis (6379)
                         ↓
                 Prometheus (9090) → Grafana (3000)
```

## Configuration

### Environment-Specific Configs

- `config/production.yml`: Production settings (high security, performance optimized)
- `config/staging.yml`: Staging settings (debugging enabled, relaxed security)
- `config/development.yml`: Development settings (minimal security, full debugging)

### Security Configuration

- SSL certificates in `deployment/ssl/`
- Network segmentation via Docker networks
- Rate limiting and security headers via Nginx
- Encrypted inter-service communication

## Monitoring and Alerting

### Prometheus Metrics

The system exposes comprehensive metrics:

- **Performance**: CPU, memory, latency, throughput
- **Security**: Taint levels, consensus failures, authentication events
- **Business**: Cache hit rates, model drift, energy consumption

### Grafana Dashboards

Pre-configured dashboards for:

- System overview and health
- Performance metrics and trends
- Security monitoring and alerts
- Component-specific metrics

### Alert Rules

Critical alerts configured in `deployment/alert_rules.yml`:

- High resource usage (CPU > 80%, Memory > 85%)
- Component failures and health issues
- Security events (taint detection, consensus failures)
- Performance degradation (high latency, low cache hit rates)

## Scaling

### Horizontal Scaling

Scale ObsidianOS instances:

```bash
# Linux/macOS
./scripts/scale.sh 3 obsidian-os

# Windows PowerShell
docker-compose up -d --scale obsidian-os=3
```

### Vertical Scaling

Modify resource limits in `docker-compose.yml`:

```yaml
deploy:
  resources:
    limits:
      cpus: "4.0"
      memory: 8G
```

## Backup and Recovery

### Automated Backups

```bash
# Create backup
./scripts/backup.sh

# Restore from backup
./scripts/restore.sh ./backups/20241024_120000.tar.gz
```

### Backup Contents

- Application data and configuration
- Docker volumes (Redis, Prometheus, Grafana)
- System state snapshots
- SSL certificates and secrets

### Recovery Procedures

1. **Component Failure**: Automatic restart via Docker health checks
2. **Data Corruption**: Restore from latest backup
3. **Security Breach**: Activate golden image recovery
4. **Performance Degradation**: Automatic rollback to stable version

## Security Hardening

### Network Security

- All services isolated in Docker network (172.20.0.0/16)
- Nginx reverse proxy with rate limiting
- SSL/TLS encryption for all external communication
- Firewall rules restricting access to metrics endpoints

### Application Security

- Non-root containers with dedicated users
- Cryptographic attestation for all changes
- Mutual authentication between components
- Taint detection and quarantine mechanisms

### Secrets Management

- Environment variables for sensitive data
- Encrypted storage for long-term secrets
- Automatic key rotation (configurable intervals)
- Secure backup of cryptographic materials

## Troubleshooting

### Common Issues

1. **Service won't start**:

   ```bash
   docker-compose logs <service-name>
   ```

2. **Health check failures**:

   ```bash
   curl -k https://localhost/health
   ```

3. **High resource usage**:

   - Check Grafana dashboards
   - Review Prometheus alerts
   - Scale horizontally if needed

4. **Security alerts**:
   - Check taint levels in monitoring
   - Review consensus mechanism status
   - Verify component attestation

### Log Locations

- Application logs: `./logs/`
- Docker logs: `docker-compose logs <service>`
- Nginx logs: Inside nginx container at `/var/log/nginx/`
- System logs: Prometheus metrics and Grafana dashboards

### Performance Tuning

1. **Cache Optimization**:

   - Monitor cache hit rates
   - Adjust cache sizes in configuration
   - Enable/disable speculative execution

2. **Resource Allocation**:

   - Monitor CPU and memory usage
   - Adjust Docker resource limits
   - Scale services based on demand

3. **Network Optimization**:
   - Tune Nginx worker processes
   - Adjust connection limits
   - Optimize SSL/TLS settings

## Maintenance

### Regular Tasks

- **Daily**: Monitor dashboards and alerts
- **Weekly**: Review backup integrity
- **Monthly**: Update security certificates
- **Quarterly**: Performance optimization review

### Updates and Patches

1. Test in staging environment
2. Create system backup
3. Deploy with gradual rollout
4. Monitor for issues
5. Rollback if necessary

### Health Monitoring

The system provides multiple health check endpoints:

- `/health`: Basic service health
- `/metrics`: Detailed performance metrics
- `/status`: Component status and taint levels

## Support

For issues and questions:

1. Check this documentation
2. Review logs and monitoring dashboards
3. Consult the ObsidianOS troubleshooting guide
4. Contact system administrators
