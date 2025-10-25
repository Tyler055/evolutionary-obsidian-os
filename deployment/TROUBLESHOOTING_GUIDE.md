# Evolutionary ObsidianOS - Troubleshooting Guide

## Table of Contents

1. [Common Issues](#common-issues)
2. [Service-Specific Troubleshooting](#service-specific-troubleshooting)
3. [Performance Issues](#performance-issues)
4. [Security Issues](#security-issues)
5. [AI Component Issues](#ai-component-issues)
6. [Network and Connectivity Issues](#network-and-connectivity-issues)
7. [Database Issues](#database-issues)
8. [Backup and Recovery Issues](#backup-and-recovery-issues)
9. [Diagnostic Tools](#diagnostic-tools)
10. [Log Analysis](#log-analysis)

## Common Issues

### Issue: Services Won't Start

#### Symptoms

- Docker containers exit immediately
- Health checks fail
- Services show "Exited" status

#### Diagnosis

```bash
# Check service status
docker-compose -f deployment/docker-compose.prod.yml ps

# Check logs for error messages
docker-compose -f deployment/docker-compose.prod.yml logs <service-name>

# Check system resources
free -h
df -h
```

#### Solutions

**Insufficient Resources**

```bash
# Check available memory
free -h
# If memory is low, stop non-essential services or add more RAM

# Check disk space
df -h /opt/obsidian-os
# If disk is full, clean up old logs and backups
find /opt/obsidian-os/logs -name "*.log" -mtime +7 -delete
find /opt/obsidian-os/backups -name "*.tar.gz" -mtime +30 -delete
```

**Permission Issues**

```bash
# Fix ownership
sudo chown -R obsidian:obsidian /opt/obsidian-os

# Fix permissions
chmod 755 /opt/obsidian-os/data
chmod 600 /opt/obsidian-os/.env
chmod 600 /opt/obsidian-os/config/ssl/*
```

**Configuration Errors**

```bash
# Validate docker-compose configuration
docker-compose -f deployment/docker-compose.prod.yml config

# Check environment variables
cat /opt/obsidian-os/.env | grep -v "PASSWORD\|SECRET\|KEY"

# Validate YAML syntax
python -c "import yaml; yaml.safe_load(open('config/production.yml'))"
```

### Issue: High Resource Usage

#### Symptoms

- CPU usage consistently > 90%
- Memory usage > 95%
- System becomes unresponsive

#### Diagnosis

```bash
# Check resource usage
htop
docker stats --no-stream

# Check for memory leaks
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.utils.memory_profiler

# Check for CPU-intensive processes
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.utils.cpu_profiler
```

#### Solutions

**Scale Resources**

```bash
# Increase container limits
# Edit deployment/docker-compose.prod.yml
# deploy:
#   resources:
#     limits:
#       memory: 32G
#       cpus: "8.0"

# Restart services with new limits
docker-compose -f deployment/docker-compose.prod.yml up -d
```

**Optimize Performance**

```bash
# Adjust adaptive fidelity settings
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.core.adaptive_fidelity --set-threshold confidence=0.8

# Clear cache if memory is high
docker-compose -f deployment/docker-compose.prod.yml exec redis redis-cli FLUSHDB
```

### Issue: Connection Timeouts

#### Symptoms

- HTTP requests timeout
- Services can't connect to database
- Inter-service communication fails

#### Diagnosis

```bash
# Check network connectivity
ping localhost
telnet localhost 8080
telnet localhost 5432

# Check firewall rules
sudo iptables -L
sudo ufw status

# Check DNS resolution
nslookup localhost
```

#### Solutions

**Network Configuration**

```bash
# Check Docker network
docker network ls
docker network inspect obsidian_network

# Restart Docker networking
sudo systemctl restart docker
docker-compose -f deployment/docker-compose.prod.yml down
docker-compose -f deployment/docker-compose.prod.yml up -d
```

**Firewall Issues**

```bash
# Allow required ports
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Check iptables rules
sudo iptables -L INPUT -n
```

## Service-Specific Troubleshooting

### ObsidianOS Core Service

#### Issue: Core Service Crashes

**Symptoms**

- Container exits with non-zero code
- Health checks fail
- API endpoints return 502/503 errors

**Diagnosis**

```bash
# Check container logs
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core

# Check Python errors
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep -i "traceback\|error\|exception"

# Check system resources
docker stats obsidian-core --no-stream
```

**Solutions**

```bash
# Restart service
docker-compose -f deployment/docker-compose.prod.yml restart obsidian-core

# If restart fails, recreate container
docker-compose -f deployment/docker-compose.prod.yml rm -f obsidian-core
docker-compose -f deployment/docker-compose.prod.yml up -d obsidian-core

# Check configuration
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.utils.config_validator
```

#### Issue: AI Components Not Responding

**Symptoms**

- Component health checks fail
- Consensus mechanism reports failures
- Taint detection not working

**Diagnosis**

```bash
# Check individual component status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.utils.component_health --component super_ai_alpha

# Check consensus status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.consensus_status --detailed

# Check for tainted components
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.taint_status
```

**Solutions**

```bash
# Restart AI components
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.core.restart_components --all

# Reset consensus if needed
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.reset_consensus

# Activate golden image recovery if severely compromised
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.recovery.activate_golden_recovery
```

### PostgreSQL Database

#### Issue: Database Connection Failures

**Symptoms**

- "Connection refused" errors
- "Too many connections" errors
- Database queries timeout

**Diagnosis**

```bash
# Check PostgreSQL status
docker-compose -f deployment/docker-compose.prod.yml logs postgres

# Check connection limits
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SHOW max_connections;"

# Check active connections
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SELECT count(*) FROM pg_stat_activity;"
```

**Solutions**

```bash
# Restart PostgreSQL
docker-compose -f deployment/docker-compose.prod.yml restart postgres

# Increase connection limits (edit docker-compose.prod.yml)
# environment:
#   POSTGRES_INITDB_ARGS: "--max_connections=200"

# Kill long-running queries
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'active' AND query_start < now() - interval '5 minutes';"
```

#### Issue: Database Performance Issues

**Symptoms**

- Slow query responses
- High CPU usage on database
- Lock timeouts

**Diagnosis**

```bash
# Check slow queries
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SELECT query, mean_time, calls FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;"

# Check locks
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SELECT * FROM pg_locks WHERE NOT granted;"

# Check database size
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SELECT pg_size_pretty(pg_database_size('obsidian_os'));"
```

**Solutions**

```bash
# Run VACUUM and ANALYZE
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "VACUUM ANALYZE;"

# Reindex if needed
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "REINDEX DATABASE obsidian_os;"

# Update statistics
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "ANALYZE;"
```

### Redis Cache

#### Issue: Redis Memory Issues

**Symptoms**

- "Out of memory" errors
- Cache misses increase dramatically
- Redis becomes unresponsive

**Diagnosis**

```bash
# Check Redis memory usage
docker-compose -f deployment/docker-compose.prod.yml exec redis redis-cli INFO memory

# Check Redis configuration
docker-compose -f deployment/docker-compose.prod.yml exec redis redis-cli CONFIG GET maxmemory

# Check key statistics
docker-compose -f deployment/docker-compose.prod.yml exec redis redis-cli INFO keyspace
```

**Solutions**

```bash
# Increase Redis memory limit
# Edit docker-compose.prod.yml:
# command: redis-server --requirepass ${REDIS_PASSWORD} --maxmemory 4gb --maxmemory-policy allkeys-lru

# Clear cache if needed
docker-compose -f deployment/docker-compose.prod.yml exec redis redis-cli FLUSHDB

# Restart Redis
docker-compose -f deployment/docker-compose.prod.yml restart redis
```

### Nginx Reverse Proxy

#### Issue: SSL Certificate Problems

**Symptoms**

- "Certificate expired" errors
- "Certificate not trusted" warnings
- SSL handshake failures

**Diagnosis**

```bash
# Check certificate expiration
openssl x509 -in /opt/obsidian-os/config/ssl/cert.pem -noout -dates

# Test SSL configuration
openssl s_client -connect localhost:443 -servername localhost

# Check Nginx configuration
docker-compose -f deployment/docker-compose.prod.yml exec nginx nginx -t
```

**Solutions**

```bash
# Renew certificates (Let's Encrypt)
sudo certbot renew

# Generate new self-signed certificates
cd /opt/obsidian-os/config/ssl
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

# Restart Nginx
docker-compose -f deployment/docker-compose.prod.yml restart nginx
```

## Performance Issues

### Issue: High Response Times

#### Symptoms

- API responses > 1000ms
- User interface feels sluggish
- Timeout errors

#### Diagnosis

```bash
# Check response time metrics
curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:8080/health"

# Check system load
uptime
htop

# Check AI component performance
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.monitoring.performance_report --duration 10m
```

#### Solutions

```bash
# Optimize adaptive fidelity
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.core.adaptive_fidelity --optimize

# Scale horizontally
docker-compose -f deployment/docker-compose.prod.yml up -d --scale obsidian-core=2

# Clear caches
docker-compose -f deployment/docker-compose.prod.yml exec redis redis-cli FLUSHDB
```

### Issue: Memory Leaks

#### Symptoms

- Memory usage continuously increases
- Out of memory errors
- System becomes unstable

#### Diagnosis

```bash
# Monitor memory usage over time
watch -n 5 'docker stats --no-stream | grep obsidian'

# Check for memory leaks in Python
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.utils.memory_profiler --duration 300

# Check garbage collection statistics
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -c "import gc; print(gc.get_stats())"
```

#### Solutions

```bash
# Restart services to clear memory
docker-compose -f deployment/docker-compose.prod.yml restart obsidian-core

# Force garbage collection
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -c "import gc; gc.collect()"

# Adjust memory limits
# Edit docker-compose.prod.yml to increase memory limits
```

## Security Issues

### Issue: Tainted Components Detected

#### Symptoms

- Taint detection alerts
- Component quarantine messages
- Consensus failures

#### Diagnosis

```bash
# Check taint status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.taint_status --detailed

# Check integrity hashes
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.integrity_check --component all

# Review security logs
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep -i "taint\|security\|integrity"
```

#### Solutions

```bash
# Isolate tainted components
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.quarantine_tainted

# Activate Ten-Minute Covenant
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.activate_covenant --reason "taint_detected"

# Restore from golden image if necessary
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.recovery.activate_golden_recovery
```

### Issue: Consensus Failures

#### Symptoms

- Bridger nodes can't reach consensus
- Critical decisions are blocked
- Security alerts about consensus

#### Diagnosis

```bash
# Check consensus status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.consensus_status --detailed

# Check Bridger node health
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.core.bridger --health-check

# Review consensus logs
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep -i "consensus\|bridger"
```

#### Solutions

```bash
# Reset consensus mechanism
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.reset_consensus

# Restart Bridger nodes
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.core.bridger --restart-nodes

# If consensus is completely broken, activate emergency mode
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.security.emergency_mode --activate
```

## AI Component Issues

### Issue: Model Loading Failures

#### Symptoms

- AI components fail to initialize
- "Model not found" errors
- Component health checks fail

#### Diagnosis

```bash
# Check model files
ls -la /opt/obsidian-os/models/
find /opt/obsidian-os/models -name "*.bin" -exec ls -lh {} \;

# Check model integrity
sha256sum /opt/obsidian-os/models/*/model.bin

# Check component initialization logs
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep -i "model\|loading\|initialization"
```

#### Solutions

```bash
# Re-download models if corrupted
cd /opt/obsidian-os/models
# Download fresh model files from your model repository

# Verify model permissions
sudo chown -R obsidian:obsidian /opt/obsidian-os/models
chmod 644 /opt/obsidian-os/models/*/*.bin

# Restart AI components
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.core.restart_components --all
```

### Issue: Evolution Pipeline Failures

#### Symptoms

- Model updates fail
- Rollback mechanisms trigger
- Evolution logs show errors

#### Diagnosis

```bash
# Check evolution pipeline status
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.evolution.pipeline_status

# Check sandbox environment
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.evolution.sandbox_status

# Review evolution logs
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep -i "evolution\|pipeline\|rollback"
```

#### Solutions

```bash
# Reset evolution pipeline
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.evolution.reset_pipeline

# Clear sandbox environment
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.evolution.clear_sandbox

# Disable evolution temporarily if needed
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core \
  python -m obsidian_os.evolution.disable_pipeline
```

## Network and Connectivity Issues

### Issue: Port Binding Failures

#### Symptoms

- "Port already in use" errors
- Services can't bind to ports
- Connection refused errors

#### Diagnosis

```bash
# Check port usage
netstat -tuln | grep -E ":(80|443|8080|8443|9090|3000|5432|6379)"
lsof -i :8080

# Check Docker port mappings
docker port obsidian-core
```

#### Solutions

```bash
# Kill processes using required ports
sudo lsof -ti:8080 | xargs sudo kill -9

# Change port mappings if needed
# Edit docker-compose.prod.yml to use different ports

# Restart Docker service
sudo systemctl restart docker
```

### Issue: DNS Resolution Problems

#### Symptoms

- Services can't resolve hostnames
- Inter-container communication fails
- External API calls fail

#### Diagnosis

```bash
# Test DNS resolution
nslookup google.com
dig @8.8.8.8 google.com

# Check Docker DNS
docker-compose -f deployment/docker-compose.prod.yml exec obsidian-core nslookup postgres

# Check /etc/resolv.conf
cat /etc/resolv.conf
```

#### Solutions

```bash
# Restart Docker networking
sudo systemctl restart docker

# Configure custom DNS
# Edit /etc/docker/daemon.json:
# {
#   "dns": ["8.8.8.8", "8.8.4.4"]
# }

# Restart containers
docker-compose -f deployment/docker-compose.prod.yml down
docker-compose -f deployment/docker-compose.prod.yml up -d
```

## Database Issues

### Issue: Database Corruption

#### Symptoms

- "Database is corrupted" errors
- Data inconsistencies
- Query failures

#### Diagnosis

```bash
# Check database integrity
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SELECT pg_database_size('obsidian_os');"

# Check for corruption
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SELECT schemaname, tablename FROM pg_tables WHERE schemaname = 'public';"

# Check PostgreSQL logs
docker-compose -f deployment/docker-compose.prod.yml logs postgres | grep -i "error\|corrupt"
```

#### Solutions

```bash
# Stop application
docker-compose -f deployment/docker-compose.prod.yml stop obsidian-core

# Restore from backup
./deployment/scripts/restore.sh /opt/obsidian-os/backups/latest_backup.tar.gz

# If backup is not available, try to repair
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "REINDEX DATABASE obsidian_os;"
```

## Backup and Recovery Issues

### Issue: Backup Failures

#### Symptoms

- Backup scripts exit with errors
- Incomplete backup files
- Backup verification fails

#### Diagnosis

```bash
# Check backup logs
tail -50 /opt/obsidian-os/logs/backup.log

# Check backup directory
ls -la /opt/obsidian-os/backups/

# Test backup script manually
./deployment/scripts/backup.sh --type config --no-encrypt
```

#### Solutions

```bash
# Fix permissions
sudo chown -R obsidian:obsidian /opt/obsidian-os/backups
chmod 755 /opt/obsidian-os/backups

# Check disk space
df -h /opt/obsidian-os

# Clean up old backups
find /opt/obsidian-os/backups -name "*.tar.gz" -mtime +30 -delete
```

### Issue: Recovery Failures

#### Symptoms

- Restore script fails
- Data not properly restored
- Services won't start after restore

#### Diagnosis

```bash
# Check restore logs
tail -50 /opt/obsidian-os/logs/restore.log

# Verify backup integrity
tar -tzf /opt/obsidian-os/backups/backup_file.tar.gz > /dev/null

# Check restored file permissions
ls -la /opt/obsidian-os/data/
```

#### Solutions

```bash
# Fix permissions after restore
sudo chown -R obsidian:obsidian /opt/obsidian-os
chmod 755 /opt/obsidian-os/data
chmod 600 /opt/obsidian-os/.env

# Restart all services
docker-compose -f deployment/docker-compose.prod.yml down
docker-compose -f deployment/docker-compose.prod.yml up -d
```

## Diagnostic Tools

### System Health Check Script

```bash
#!/bin/bash
# Quick diagnostic script

echo "=== ObsidianOS Diagnostic Report ==="
echo "Timestamp: $(date)"
echo ""

echo "=== System Resources ==="
echo "Memory:"
free -h
echo ""
echo "Disk:"
df -h /opt/obsidian-os
echo ""
echo "CPU Load:"
uptime
echo ""

echo "=== Docker Status ==="
docker --version
docker-compose --version
docker system df
echo ""

echo "=== Service Status ==="
cd /opt/obsidian-os
docker-compose -f deployment/docker-compose.prod.yml ps
echo ""

echo "=== Network Connectivity ==="
curl -s -o /dev/null -w "HTTP Status: %{http_code}, Time: %{time_total}s\n" http://localhost:8080/health
echo ""

echo "=== Recent Errors ==="
docker-compose -f deployment/docker-compose.prod.yml logs --tail=20 obsidian-core | grep -i error
echo ""

echo "=== End of Report ==="
```

### Performance Monitoring Script

```bash
#!/bin/bash
# Performance monitoring script

echo "=== Performance Monitoring ==="
echo "Timestamp: $(date)"
echo ""

echo "=== Resource Usage ==="
docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}"
echo ""

echo "=== Response Times ==="
for endpoint in /health /api/v1/status; do
    time=$(curl -s -o /dev/null -w "%{time_total}" http://localhost:8080$endpoint)
    echo "$endpoint: ${time}s"
done
echo ""

echo "=== Cache Statistics ==="
docker-compose -f deployment/docker-compose.prod.yml exec redis redis-cli INFO stats | grep -E "keyspace_hits|keyspace_misses"
echo ""

echo "=== Database Performance ==="
docker-compose -f deployment/docker-compose.prod.yml exec postgres \
  psql -U obsidian -d obsidian_os -c "SELECT count(*) as active_connections FROM pg_stat_activity WHERE state = 'active';"
```

## Log Analysis

### Important Log Locations

```bash
# Application logs
/opt/obsidian-os/logs/

# Container logs
docker-compose -f deployment/docker-compose.prod.yml logs <service>

# System logs
journalctl -u docker

# Nginx access logs
docker-compose -f deployment/docker-compose.prod.yml exec nginx cat /var/log/nginx/access.log
```

### Log Analysis Commands

```bash
# Find errors in the last hour
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core --since 1h | grep -i error

# Count error types
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep -i error | sort | uniq -c

# Monitor logs in real-time
docker-compose -f deployment/docker-compose.prod.yml logs -f obsidian-core

# Search for specific patterns
docker-compose -f deployment/docker-compose.prod.yml logs obsidian-core | grep -E "taint|consensus|security"
```

### Log Rotation and Cleanup

```bash
# Clean up old logs
find /opt/obsidian-os/logs -name "*.log" -mtime +7 -delete

# Rotate Docker logs
docker system prune -f

# Configure log rotation
# Add to /etc/logrotate.d/obsidian-os:
# /opt/obsidian-os/logs/*.log {
#     daily
#     rotate 7
#     compress
#     delaycompress
#     missingok
#     notifempty
# }
```

---

**Emergency Contact Information**

- **Technical Support**: [24/7 Hotline]
- **Security Team**: [Emergency Contact]
- **System Administrator**: [Primary Contact]

**Remember**: Always create a backup before making any significant changes to the system.
