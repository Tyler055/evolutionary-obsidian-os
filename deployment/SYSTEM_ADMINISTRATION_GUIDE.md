# ObsidianOS System Administration Guide

## Table of Contents

1. [Daily Operations](#daily-operations)
2. [System Monitoring](#system-monitoring)
3. [User Management](#user-management)
4. [Configuration Management](#configuration-management)
5. [Performance Tuning](#performance-tuning)
6. [Security Management](#security-management)
7. [Backup and Recovery](#backup-and-recovery)
8. [Troubleshooting](#troubleshooting)
9. [Maintenance Procedures](#maintenance-procedures)
10. [Emergency Procedures](#emergency-procedures)

## Daily Operations

### Morning Checklist

Execute these tasks every morning to ensure system health:

```bash
# 1. Run comprehensive health check
cd /opt/obsidian-os
./deployment/scripts/health_check.sh --comprehensive

# 2. Check system resources
df -h
free -h
docker stats --no-stream

# 3. Review overnight alerts
docker-compose logs alertmanager | grep "$(date +%Y-%m-%d)"

# 4. Verify backup completion
ls -la backups/ | tail -5
grep "Backup Completed Successfully" logs/backup.log | tail -1

# 5. Check AI component status
docker-compose exec obsidian-core python -m obsidian_os.utils.component_health --all

# 6. Review security status
docker-compose exec obsidian-core python -m obsidian_os.security.taint_status
```

### Evening Review

Perform these checks at the end of each day:

```bash
# 1. Review daily performance metrics
curl -s "http://localhost:9090/api/v1/query?query=rate(obsidian_requests_total[24h])"

# 2. Check error rates
curl -s "http://localhost:9090/api/v1/query?query=rate(obsidian_errors_total[24h])"

# 3. Verify consensus status
docker-compose exec obsidian-core python -m obsidian_os.security.consensus_status --detailed

# 4. Check evolution pipeline
docker-compose exec obsidian-core python -m obsidian_os.evolution.pipeline_status

# 5. Review Ten-Minute Covenant status
docker-compose exec obsidian-core python -m obsidian_os.security.covenant_status
```

## System Monitoring

### Key Metrics to Monitor

#### System Health Metrics

- **Service Availability**: Target 99.9% uptime
- **Response Time**: P95 < 500ms, P99 < 1000ms
- **Error Rate**: < 0.1% of total requests
- **Resource Utilization**: CPU < 80%, Memory < 85%, Disk < 90%

#### AI-Specific Metrics

- **Consensus Success Rate**: > 99.5%
- **Taint Detection Accuracy**: > 95%
- **Model Drift**: KL divergence < 0.1 from baseline
- **Cache Hit Rate**: L0 > 90%, L1 > 80%, L2 > 70%

### Monitoring Commands

```bash
# Real-time system monitoring
watch -n 5 'docker stats --no-stream'

# Check Prometheus metrics
curl "http://localhost:9090/api/v1/query?query=up"

# Monitor AI component health
watch -n 30 'docker-compose exec obsidian-core python -m obsidian_os.utils.component_health --summary'

# Check consensus mechanism
docker-compose exec obsidian-core python -m obsidian_os.security.consensus_status --monitor

# Monitor cache performance
docker-compose exec obsidian-core python -m obsidian_os.utils.cache_stats --live
```

### Alert Management

#### Viewing Active Alerts

```bash
# Check Alertmanager for active alerts
curl -s http://localhost:9093/api/v1/alerts | jq '.data[] | select(.status.state == "active")'

# View Grafana alerts
curl -s -u admin:${GRAFANA_PASSWORD} http://localhost:3000/api/alerts

# Check system logs for alert triggers
journalctl -u docker --since "1 hour ago" | grep -i alert
```

#### Silencing Alerts

```bash
# Silence an alert for maintenance (example)
curl -X POST http://localhost:9093/api/v1/silences \
  -H "Content-Type: application/json" \
  -d '{
    "matchers": [
      {"name": "alertname", "value": "HighCPUUsage", "isRegex": false}
    ],
    "startsAt": "'$(date -Iseconds)'",
    "endsAt": "'$(date -d '+2 hours' -Iseconds)'",
    "createdBy": "admin",
    "comment": "Planned maintenance"
  }'
```

## User Management

### Administrative Users

#### Adding a New Administrator

```bash
# Create system user
sudo useradd -m -s /bin/bash -G docker obsidian-admin

# Set password
sudo passwd obsidian-admin

# Add to ObsidianOS admin group (if implemented)
docker-compose exec obsidian-core python -m obsidian_os.auth.add_user \
  --username obsidian-admin --role administrator --email admin@example.com
```

#### Managing User Permissions

```bash
# List current users
docker-compose exec obsidian-core python -m obsidian_os.auth.list_users

# Update user role
docker-compose exec obsidian-core python -m obsidian_os.auth.update_user \
  --username user123 --role operator

# Disable user account
docker-compose exec obsidian-core python -m obsidian_os.auth.disable_user \
  --username user123

# Enable MFA for user
docker-compose exec obsidian-core python -m obsidian_os.auth.enable_mfa \
  --username user123
```

### API Key Management

```bash
# Generate new API key
docker-compose exec obsidian-core python -m obsidian_os.auth.generate_api_key \
  --username service-account --scope read-only

# List active API keys
docker-compose exec obsidian-core python -m obsidian_os.auth.list_api_keys

# Revoke API key
docker-compose exec obsidian-core python -m obsidian_os.auth.revoke_api_key \
  --key-id abc123def456
```

## Configuration Management

### Environment Configuration

#### Updating Configuration Files

```bash
# Backup current configuration
cp config/production.yml config/production.yml.backup.$(date +%s)

# Validate new configuration
python deployment/scripts/validate_config.py --config-file config/production.yml

# Apply configuration changes (requires restart)
docker-compose down
docker-compose up -d

# Verify configuration applied correctly
docker-compose exec obsidian-core python -m obsidian_os.utils.config_status
```

#### Managing Environment Variables

```bash
# Update .env file (backup first)
cp .env .env.backup.$(date +%s)

# Edit environment variables
nano .env

# Restart services to apply changes
docker-compose restart obsidian-core
```

### SSL Certificate Management

#### Renewing SSL Certificates

```bash
# Check certificate expiration
openssl x509 -in config/ssl/cert.pem -noout -dates

# Renew Let's Encrypt certificates
sudo certbot renew --dry-run
sudo certbot renew

# Update ObsidianOS certificates
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem config/ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem config/ssl/key.pem
sudo chown obsidian:obsidian config/ssl/*.pem

# Restart nginx to load new certificates
docker-compose restart nginx
```

#### Certificate Validation

```bash
# Test SSL configuration
openssl s_client -connect localhost:443 -servername localhost

# Check certificate chain
openssl verify -CAfile config/ssl/ca.pem config/ssl/cert.pem

# Validate certificate matches private key
openssl x509 -noout -modulus -in config/ssl/cert.pem | openssl md5
openssl rsa -noout -modulus -in config/ssl/key.pem | openssl md5
```

## Performance Tuning

### Resource Optimization

#### CPU Optimization

```bash
# Check CPU usage patterns
htop
docker stats --format "table {{.Container}}\t{{.CPUPerc}}"

# Adjust CPU limits in docker-compose.yml
# deploy:
#   resources:
#     limits:
#       cpus: "16.0"
#     reservations:
#       cpus: "8.0"

# Apply changes
docker-compose up -d --force-recreate obsidian-core
```

#### Memory Optimization

```bash
# Monitor memory usage
free -h
docker stats --format "table {{.Container}}\t{{.MemUsage}}\t{{.MemPerc}}"

# Check for memory leaks
docker-compose exec obsidian-core python -m obsidian_os.utils.memory_profiler

# Adjust memory limits
# Edit docker-compose.yml memory settings and restart
```

#### Storage Optimization

```bash
# Check disk usage
df -h
du -sh /opt/obsidian-os/*

# Clean up old data
docker system prune -f
find logs/ -name "*.log" -mtime +7 -delete
find backups/ -name "*.tar.gz" -mtime +30 -delete

# Optimize database
docker-compose exec postgres psql -U obsidian -d obsidian_os -c "VACUUM ANALYZE;"
```

### AI Performance Tuning

#### Adaptive Fidelity Configuration

```bash
# Check current settings
docker-compose exec obsidian-core python -m obsidian_os.core.adaptive_fidelity --show-config

# Tune performance thresholds
docker-compose exec obsidian-core python -m obsidian_os.core.adaptive_fidelity \
  --set-threshold confidence=0.9 latency=300

# Monitor performance impact
docker-compose exec obsidian-core python -m obsidian_os.monitoring.performance_report --duration 1h
```

#### Cache Optimization

```bash
# Check cache statistics
docker-compose exec obsidian-core python -m obsidian_os.utils.cache_stats

# Adjust cache sizes (edit config/production.yml)
# performance:
#   caching:
#     l0_size: 2GB
#     l1_size: 8GB
#     l2_size: 32GB

# Clear cache if needed
docker-compose exec redis redis-cli FLUSHDB
```

## Security Management

### Security Monitoring

#### Daily Security Checks

```bash
# Check for tainted components
docker-compose exec obsidian-core python -m obsidian_os.security.taint_status --detailed

# Review security logs
docker-compose logs obsidian-core | grep -i "security\|taint\|consensus"

# Check failed authentication attempts
docker-compose logs nginx | grep "401\|403"

# Verify cryptographic integrity
docker-compose exec obsidian-core python -m obsidian_os.security.crypto_verify --all
```

#### Security Incident Response

```bash
# Immediate isolation of compromised components
docker-compose exec obsidian-core python -m obsidian_os.security.emergency_isolation \
  --component <component_name>

# Activate Ten-Minute Covenant protocol
docker-compose exec obsidian-core python -m obsidian_os.security.activate_covenant \
  --reason "security_breach"

# Generate security incident report
docker-compose exec obsidian-core python -m obsidian_os.security.incident_report \
  --output logs/security_incident_$(date +%Y%m%d_%H%M%S).json
```

### Access Control Management

#### Certificate Management

```bash
# Check certificate status
openssl x509 -in config/ssl/cert.pem -noout -text

# Rotate internal certificates
docker-compose exec obsidian-core python -m obsidian_os.security.rotate_certificates

# Update CA trust store
docker-compose exec obsidian-core python -m obsidian_os.security.update_ca_store
```

#### Firewall Management

```bash
# Check current firewall rules
sudo ufw status verbose

# Add new rule for specific IP
sudo ufw allow from 192.168.1.100 to any port 8080

# Remove rule
sudo ufw delete allow from 192.168.1.100 to any port 8080

# Block suspicious IP
sudo ufw deny from 10.0.0.100
```

## Backup and Recovery

### Backup Operations

#### Manual Backup

```bash
# Full system backup
./deployment/scripts/backup.sh --type full

# Incremental backup
./deployment/scripts/backup.sh --type incremental

# Configuration only backup
./deployment/scripts/backup.sh --type config

# Verify backup integrity
tar -tzf backups/$(ls -t backups/ | head -1) > /dev/null && echo "Backup OK"
```

#### Automated Backup Management

```bash
# Check backup schedule
crontab -l

# View backup logs
tail -50 logs/backup.log

# Test backup script
./deployment/scripts/backup.sh --type config --no-encrypt --output-dir /tmp/test-backup
```

### Recovery Operations

#### Service Recovery

```bash
# Restart single service
docker-compose restart <service-name>

# Recreate service from scratch
docker-compose rm -f <service-name>
docker-compose up -d <service-name>

# Full system restart
docker-compose down
docker-compose up -d
```

#### Data Recovery

```bash
# Stop services before recovery
docker-compose down

# Restore from backup
./deployment/scripts/restore.sh --backup-path backups/backup_20241025_020000.tar.gz

# Start services
docker-compose up -d

# Verify recovery
./deployment/scripts/health_check.sh --comprehensive
```

#### Golden Image Recovery

```bash
# Activate golden image recovery
docker-compose exec obsidian-core python -m obsidian_os.recovery.activate_golden_recovery

# Monitor recovery process
docker-compose logs -f obsidian-core | grep "recovery"

# Verify system integrity after recovery
docker-compose exec obsidian-core python -m obsidian_os.security.integrity_check --full
```

## Troubleshooting

### Common Issues

#### Service Won't Start

```bash
# Check service status
docker-compose ps

# View service logs
docker-compose logs <service-name>

# Check system resources
free -h
df -h

# Restart with fresh containers
docker-compose rm -f <service-name>
docker-compose up -d <service-name>
```

#### High Resource Usage

```bash
# Identify resource-intensive processes
htop
docker stats --no-stream

# Check for memory leaks
docker-compose exec obsidian-core python -m obsidian_os.utils.memory_profiler

# Scale resources if needed
docker-compose up -d --scale obsidian-core=2
```

#### Network Connectivity Issues

```bash
# Check port availability
netstat -tuln | grep -E ":(80|443|8080|8443|9090|3000|5432|6379)"

# Test internal connectivity
docker-compose exec obsidian-core ping postgres
docker-compose exec obsidian-core ping redis

# Check DNS resolution
docker-compose exec obsidian-core nslookup google.com
```

### Log Analysis

#### Important Log Locations

```bash
# Application logs
tail -f logs/obsidian-core.log

# Container logs
docker-compose logs -f obsidian-core

# System logs
journalctl -u docker -f

# Nginx access logs
docker-compose exec nginx tail -f /var/log/nginx/access.log
```

#### Log Analysis Commands

```bash
# Find errors in the last hour
docker-compose logs obsidian-core --since 1h | grep -i error

# Count error types
docker-compose logs obsidian-core | grep -i error | sort | uniq -c

# Search for specific patterns
docker-compose logs obsidian-core | grep -E "taint|consensus|security"

# Monitor logs in real-time with filtering
docker-compose logs -f obsidian-core | grep --line-buffered -i "error\|warning"
```

## Maintenance Procedures

### Weekly Maintenance

#### System Updates

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Update Docker images
docker-compose pull

# Restart services with new images
docker-compose up -d

# Clean up old images
docker image prune -f
```

#### Database Maintenance

```bash
# Optimize database
docker-compose exec postgres psql -U obsidian -d obsidian_os -c "VACUUM ANALYZE;"

# Check database size
docker-compose exec postgres psql -U obsidian -d obsidian_os -c "SELECT pg_size_pretty(pg_database_size('obsidian_os'));"

# Reindex if needed
docker-compose exec postgres psql -U obsidian -d obsidian_os -c "REINDEX DATABASE obsidian_os;"
```

#### Log Rotation and Cleanup

```bash
# Clean up old logs
find logs/ -name "*.log" -mtime +30 -delete

# Rotate Docker logs
docker system prune -f

# Clean up old backups
find backups/ -name "*.tar.gz" -mtime +90 -delete
```

### Monthly Maintenance

#### Security Updates

```bash
# Update SSL certificates
sudo certbot renew

# Rotate API keys (if applicable)
docker-compose exec obsidian-core python -m obsidian_os.auth.rotate_api_keys --older-than 30d

# Review user accounts
docker-compose exec obsidian-core python -m obsidian_os.auth.audit_users
```

#### Performance Review

```bash
# Generate performance report
docker-compose exec obsidian-core python -m obsidian_os.monitoring.monthly_report

# Review resource utilization trends
curl "http://localhost:9090/api/v1/query_range?query=rate(node_cpu_seconds_total[1h])&start=$(date -d '30 days ago' +%s)&end=$(date +%s)&step=3600"

# Optimize based on usage patterns
docker-compose exec obsidian-core python -m obsidian_os.optimization.analyze_usage --period 30d
```

## Emergency Procedures

### System Recovery Checklist

1. **Assess Situation**

   - Determine scope of failure
   - Check if data is intact
   - Identify affected components

2. **Immediate Actions**

   - Stop further damage
   - Isolate affected systems
   - Activate backup systems if available

3. **Recovery Steps**

   - Restore from latest backup
   - Verify data integrity
   - Test critical functionality

4. **Post-Recovery**
   - Monitor system stability
   - Document incident
   - Update procedures if needed

### Emergency Commands

```bash
# Emergency system shutdown
docker-compose down

# Force stop all containers
docker stop $(docker ps -q)

# Emergency backup
./deployment/scripts/backup.sh --type full --output-dir /emergency/backup

# Activate golden image recovery
docker-compose exec obsidian-core python -m obsidian_os.recovery.emergency_recovery

# Check system integrity
docker-compose exec obsidian-core python -m obsidian_os.security.emergency_audit
```

### Contact Information

- **Emergency Hotline**: [24/7 Support Number]
- **Technical Lead**: [Contact Information]
- **Security Team**: [Contact Information]
- **Management**: [Contact Information]

---

**Note**: This guide should be reviewed and updated quarterly to ensure accuracy and completeness. All procedures should be tested in a non-production environment before implementation.
