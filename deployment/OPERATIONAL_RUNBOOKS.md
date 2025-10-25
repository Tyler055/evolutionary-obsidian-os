# Evolutionary ObsidianOS - Operational Runbooks

## Table of Contents

1. [Daily Operations](#daily-operations)
2. [System Monitoring](#system-monitoring)
3. [Incident Response](#incident-response)
4. [Maintenance Procedures](#maintenance-procedures)
5. [Backup and Recovery](#backup-and-recovery)
6. [Performance Tuning](#performance-tuning)
7. [Security Operations](#security-operations)
8. [Scaling Operations](#scaling-operations)

## Daily Operations

### Morning Health Check Routine

**Frequency**: Daily at 8:00 AM  
**Duration**: 15-20 minutes  
**Responsibility**: System Administrator

#### Checklist

```bash
# 1. Check overall system status
cd /opt/obsidian-os
./deployment/scripts/health_check.sh --comprehensive

# 2. Review overnight alerts
docker-compose -f deployment/docker-compose.prod.yml logs alertmanager | grep "$(date +%Y-%m-%d)"

# 3. Check resource utilization
docker stats --no-stream
df -h /opt/obsidian-os

# 4. Verify backup completion
ls -la /opt/obsidian-os/backups/ | tail -5
grep "Backup Completed Successfully" /opt/obsidian-os/logs/backup.log | tail -1

# 5. Check AI component health
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.utils.component_health --all --timeout 30

# 6. Review security status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.taint_status
```

#### Expected Results

- All health checks should return "PASSED"
- No critical alerts in the last 24 hours
- CPU usage < 80%, Memory usage < 85%, Disk usage < 90%
- Backup completed successfully within the last 24 hours
- All AI components report "healthy" status
- No tainted components detected

#### Escalation

If any check fails, follow the [Incident Response](#incident-response) procedures.

### Evening System Review

**Frequency**: Daily at 6:00 PM  
**Duration**: 10-15 minutes  
**Responsibility**: System Administrator

#### Checklist

```bash
# 1. Review daily performance metrics
curl -s "http://localhost:9090/api/v1/query?query=rate(obsidian_requests_total[24h])" | jq .

# 2. Check error rates
curl -s "http://localhost:9090/api/v1/query?query=rate(obsidian_errors_total[24h])" | jq .

# 3. Review consensus status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.consensus_status --detailed

# 4. Check evolution pipeline status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.evolution.pipeline_status

# 5. Verify Ten-Minute Covenant protocol
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.covenant_status
```

## System Monitoring

### Key Performance Indicators (KPIs)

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

### Monitoring Dashboard Access

```bash
# Grafana Dashboard
# URL: http://localhost:3000
# Default credentials: admin / [GRAFANA_PASSWORD from .env]

# Prometheus Metrics
# URL: http://localhost:9090

# Key dashboards to monitor:
# 1. ObsidianOS Overview - System health and performance
# 2. AI Components - Individual component status
# 3. Security Dashboard - Taint detection and consensus
# 4. Performance Metrics - Response times and throughput
```

### Alert Thresholds

#### Critical Alerts (Immediate Response Required)

- Service down for > 2 minutes
- CPU usage > 95% for > 5 minutes
- Memory usage > 95% for > 3 minutes
- Disk usage > 95%
- Error rate > 1% for > 5 minutes
- Consensus failure detected
- Tainted component count > 0

#### Warning Alerts (Response Within 1 Hour)

- CPU usage > 80% for > 15 minutes
- Memory usage > 85% for > 10 minutes
- Disk usage > 90%
- Response time P95 > 1000ms for > 10 minutes
- Cache hit rate < 70% for > 30 minutes

### Log Analysis

```bash
# View real-time logs
docker-compose -f deployment/docker-compose.prod.yml logs -f obsidian-core

# Search for errors in the last hour
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core --since 1h | grep -i error

# Check consensus logs
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep "consensus"

# Monitor taint detection
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep "taint"

# Check performance logs
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep "performance"
```

## Incident Response

### Severity Levels

#### Severity 1 (Critical) - Response Time: Immediate

- Complete system outage
- Data corruption detected
- Security breach confirmed
- Multiple AI components tainted

#### Severity 2 (High) - Response Time: 15 minutes

- Single service failure
- Performance degradation > 50%
- Single AI component tainted
- Backup failure

#### Severity 3 (Medium) - Response Time: 1 hour

- Minor performance issues
- Non-critical alerts
- Configuration warnings

#### Severity 4 (Low) - Response Time: Next business day

- Documentation updates needed
- Minor optimization opportunities

### Incident Response Procedures

#### Step 1: Initial Assessment

```bash
# Quick system overview
./deployment/scripts/health_check.sh

# Check service status
docker-compose -f deployment/docker-compose.prod.yml ps

# Review recent logs
docker-compose -f deployment/docker-compose.prod.yml logs --tail=100 obsidian-core
```

#### Step 2: Immediate Stabilization

For service failures:

```bash
# Restart failed service
docker-compose -f deployment/docker-compose.prod.yml restart <service-name>

# If restart fails, check logs and rebuild
docker-compose -f deployment/docker-compose.prod.yml logs <service-name>
docker-compose -f deployment/docker-compose.prod.yml up -d --force-recreate <service-name>
```

For performance issues:

```bash
# Check resource usage
docker stats --no-stream
htop

# Scale up if needed
docker-compose -f deployment/docker-compose.prod.yml up -d --scale obsidian-core=2
```

For security incidents:

```bash
# Activate Ten-Minute Covenant if needed
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.activate_covenant --reason "security_incident"

# Isolate tainted components
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.quarantine_tainted
```

#### Step 3: Root Cause Analysis

```bash
# Generate diagnostic report
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.utils.diagnostic_report --output /app/logs/incident_$(date +%Y%m%d_%H%M%S).json

# Check system events
journalctl -u docker --since "1 hour ago"

# Analyze performance metrics
curl "http://localhost:9090/api/v1/query_range?query=rate(obsidian_requests_total[5m])&start=$(date -d '1 hour ago' +%s)&end=$(date +%s)&step=60"
```

#### Step 4: Recovery Verification

```bash
# Run comprehensive health check
./deployment/scripts/health_check.sh --comprehensive

# Verify AI component integrity
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.integrity_check --full

# Test critical functionality
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.tests.smoke_test
```

### Emergency Contacts

- **Primary On-Call**: [Phone/Email]
- **Secondary On-Call**: [Phone/Email]
- **Security Team**: [Phone/Email]
- **Management Escalation**: [Phone/Email]

## Maintenance Procedures

### Weekly Maintenance Window

**Schedule**: Sunday 2:00 AM - 4:00 AM UTC  
**Duration**: 2 hours maximum  
**Responsibility**: System Administrator

#### Pre-Maintenance Checklist

```bash
# 1. Create system backup
./deployment/scripts/backup.sh --type full

# 2. Verify backup integrity
ls -la /opt/obsidian-os/backups/
tar -tzf /opt/obsidian-os/backups/$(ls -t /opt/obsidian-os/backups/ | head -1) > /dev/null

# 3. Check system health
./deployment/scripts/health_check.sh --comprehensive

# 4. Document current system state
docker-compose -f deployment/docker-compose.prod.yml ps > /tmp/pre_maintenance_state.txt
docker stats --no-stream > /tmp/pre_maintenance_resources.txt
```

#### Maintenance Tasks

```bash
# 1. Update Docker images (if available)
docker-compose -f deployment/docker-compose.prod.yml pull

# 2. Restart services with new images
docker-compose -f deployment/docker-compose.prod.yml up -d

# 3. Clean up old Docker images
docker image prune -f

# 4. Clean up old logs
find /opt/obsidian-os/logs -name "*.log" -mtime +30 -delete

# 5. Optimize database
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "VACUUM ANALYZE;"

# 6. Clear old cache entries
docker-compose -f deployment/docker-compose.prod.yml exec redis \
  redis-cli FLUSHDB
```

#### Post-Maintenance Verification

```bash
# 1. Verify all services are running
docker-compose -f deployment/docker-compose.prod.yml ps

# 2. Run health checks
./deployment/scripts/health_check.sh --comprehensive

# 3. Test critical functionality
curl -k https://localhost/health
curl -k https://localhost/api/v1/status

# 4. Monitor for 30 minutes
watch -n 30 'docker stats --no-stream'
```

### Monthly Maintenance Tasks

#### SSL Certificate Renewal

```bash
# Check certificate expiration
openssl x509 -in /opt/obsidian-os/config/ssl/cert.pem -noout -dates

# Renew Let's Encrypt certificates (if applicable)
sudo certbot renew --dry-run
sudo certbot renew

# Update ObsidianOS certificates
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem /opt/obsidian-os/config/ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem /opt/obsidian-os/config/ssl/key.pem
sudo chown obsidian:obsidian /opt/obsidian-os/config/ssl/*.pem

# Restart nginx to load new certificates
docker-compose -f deployment/docker-compose.prod.yml restart nginx
```

#### System Updates

```bash
# Update system packages
sudo apt update && sudo apt list --upgradable
sudo apt upgrade -y

# Update Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Restart system if kernel updates were installed
if [ -f /var/run/reboot-required ]; then
    echo "System reboot required"
    # Schedule reboot during maintenance window
fi
```

## Backup and Recovery

### Backup Strategy

#### Backup Types

- **Full Backup**: Complete system state (weekly)
- **Incremental Backup**: Changes since last backup (daily)
- **Configuration Backup**: Config files only (before changes)

#### Backup Schedule

```bash
# View current backup schedule
crontab -l

# Modify backup schedule
crontab -e
```

#### Manual Backup

```bash
# Full backup
./deployment/scripts/backup.sh --type full --output-dir /opt/obsidian-os/backups

# Incremental backup
./deployment/scripts/backup.sh --type incremental

# Configuration only
./deployment/scripts/backup.sh --type config
```

### Recovery Procedures

#### Service Recovery

```bash
# Restart single service
docker-compose -f deployment/docker-compose.prod.yml restart <service-name>

# Recreate service from scratch
docker-compose -f deployment/docker-compose.prod.yml rm -f <service-name>
docker-compose -f deployment/docker-compose.prod.yml up -d <service-name>
```

#### Data Recovery

```bash
# Stop services
docker-compose -f deployment/docker-compose.prod.yml down

# Restore from backup
./deployment/scripts/restore.sh /opt/obsidian-os/backups/backup_20241025_020000.tar.gz

# Start services
docker-compose -f deployment/docker-compose.prod.yml up -d

# Verify recovery
./deployment/scripts/health_check.sh --comprehensive
```

#### Golden Image Recovery

```bash
# Activate golden image recovery
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.recovery.activate_golden_recovery

# Monitor recovery process
docker-compose -f deployment/docker-compose.prod.yml logs -f obsidian-core | grep "recovery"

# Verify system integrity after recovery
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.integrity_check --full
```

## Performance Tuning

### Resource Optimization

#### CPU Optimization

```bash
# Check CPU usage patterns
docker stats --no-stream
htop

# Adjust CPU limits in docker-compose.yml
# For high-load scenarios, increase CPU allocation:
# deploy:
#   resources:
#     limits:
#       cpus: "16.0"
#     reservations:
#       cpus: "8.0"
```

#### Memory Optimization

```bash
# Monitor memory usage
free -h
docker stats --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}"

# Adjust memory limits
# For high-memory workloads:
# deploy:
#   resources:
#     limits:
#       memory: 64G
#     reservations:
#       memory: 32G
```

#### Storage Optimization

```bash
# Check disk usage
df -h
du -sh /opt/obsidian-os/*

# Clean up old data
docker system prune -f
find /opt/obsidian-os/logs -name "*.log" -mtime +7 -delete
find /opt/obsidian-os/backups -name "*.tar.gz" -mtime +30 -delete
```

### AI Performance Tuning

#### Adaptive Fidelity Configuration

```bash
# Check current adaptive fidelity settings
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.core.adaptive_fidelity --show-config

# Tune performance thresholds
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.core.adaptive_fidelity --set-threshold confidence=0.9 latency=300

# Monitor performance impact
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.monitoring.performance_report --duration 1h
```

#### Cache Optimization

```bash
# Check cache hit rates
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.utils.cache_stats

# Adjust cache sizes based on usage patterns
# Edit config/production.yml:
# performance:
#   caching:
#     l0_size: 2GB  # Increase for better hit rates
#     l1_size: 8GB
#     l2_size: 32GB
```

## Security Operations

### Security Monitoring

#### Daily Security Checks

```bash
# Check for tainted components
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.taint_status --detailed

# Review security logs
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep -i "security\|taint\|consensus"

# Check failed authentication attempts
docker-compose -f deployment/docker-compose.prod.yml logs nginx | grep "401\|403"

# Verify cryptographic integrity
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.crypto_verify --all
```

#### Security Incident Response

```bash
# Immediate isolation of compromised components
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.emergency_isolation --component <component_name>

# Activate Ten-Minute Covenant protocol
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.activate_covenant --reason "security_breach"

# Generate security incident report
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.incident_report --output /app/logs/security_incident_$(date +%Y%m%d_%H%M%S).json
```

### Access Control Management

#### User Management

```bash
# List current users (if applicable)
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.auth.list_users

# Add new administrative user
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.auth.add_user --username admin2 --role administrator

# Revoke user access
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.auth.revoke_user --username old_admin
```

#### Certificate Management

```bash
# Check certificate status
openssl x509 -in /opt/obsidian-os/config/ssl/cert.pem -noout -text

# Rotate internal certificates
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.rotate_certificates

# Update CA trust store
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.update_ca_store
```

## Scaling Operations

### Horizontal Scaling

#### Scale Up Operations

```bash
# Scale ObsidianOS core instances
docker-compose -f deployment/docker-compose.prod.yml up -d --scale obsidian-core=3

# Verify load distribution
curl -s http://localhost/api/v1/status | jq '.instance_id'

# Monitor resource usage across instances
docker stats --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}"
```

#### Scale Down Operations

```bash
# Gracefully reduce instances
docker-compose -f deployment/docker-compose.prod.yml up -d --scale obsidian-core=1

# Verify single instance operation
docker-compose -f deployment/docker-compose.prod.yml ps obsidian-core
```

### Vertical Scaling

#### Resource Adjustment

```bash
# Stop services
docker-compose -f deployment/docker-compose.prod.yml down

# Edit resource limits in docker-compose.prod.yml
nano deployment/docker-compose.prod.yml

# Restart with new resource allocation
docker-compose -f deployment/docker-compose.prod.yml up -d

# Verify new resource limits
docker inspect obsidian-core | jq '.[0].HostConfig.Memory'
```

### Load Testing

```bash
# Run load test to determine scaling needs
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.tests.load_test --duration 300 --concurrent_users 100

# Monitor performance during load test
watch -n 5 'docker stats --no-stream'

# Analyze results
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.tests.analyze_load_test --report /app/logs/load_test_results.json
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

### Contact Information

- **Emergency Hotline**: [24/7 Support Number]
- **Technical Lead**: [Contact Information]
- **Security Team**: [Contact Information]
- **Management**: [Contact Information]

---

**Note**: This runbook should be reviewed and updated quarterly to ensure accuracy and completeness. All procedures should be tested in a non-production environment before implementation.
