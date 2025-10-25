# ObsidianOS Operations Manual

## Overview

This manual provides comprehensive operational procedures for managing the ObsidianOS system in production environments. It covers daily operations, monitoring, maintenance, and emergency procedures.

## Daily Operations

### System Health Monitoring

#### Morning Health Check

```bash
# Daily system health verification
python -m obsidian_os.diagnostics.daily_health_check

# Check component status
python -m obsidian_os.diagnostics.component_status

# Review overnight logs
tail -n 100 /opt/obsidian-os/logs/system.log
```

#### Key Metrics to Monitor

1. **System Health Score**: Should be > 0.8
2. **Component Health**: All components > 0.7
3. **Response Times**: P95 < 2000ms, P99 < 5000ms
4. **Throughput**: Baseline > 50 req/s
5. **Memory Usage**: < 80% of available RAM
6. **Error Rate**: < 1% of total requests

### Performance Monitoring

#### Real-Time Monitoring

```bash
# Monitor system performance
python -m obsidian_os.monitoring.realtime_monitor

# Check adaptive fidelity effectiveness
python -m obsidian_os.monitoring.fidelity_analysis

# Monitor resource utilization
python -m obsidian_os.monitoring.resource_monitor
```

#### Performance Alerts

Monitor for these critical alerts:

- **High Response Time**: P95 > 3000ms
- **Low Throughput**: < 30 req/s sustained
- **Memory Pressure**: > 90% RAM usage
- **Component Degradation**: Health score < 0.5
- **Consensus Failures**: > 5% consensus timeouts

### Security Operations

#### Daily Security Checks

```bash
# Security status verification
python -m obsidian_os.security.daily_security_check

# Check for tainted components
python -m obsidian_os.security.taint_detection_scan

# Verify cryptographic integrity
python -m obsidian_os.security.crypto_integrity_check
```

#### Key Rotation Schedule

```bash
# Manual key rotation (if needed)
python -m obsidian_os.security.rotate_keys

# Check key rotation status
python -m obsidian_os.security.key_status

# Verify key distribution
python -m obsidian_os.security.verify_key_distribution
```

## System Administration

### Component Management

#### Starting/Stopping Components

```bash
# Stop specific component
python -m obsidian_os.admin.stop_component --component sentinel

# Start specific component
python -m obsidian_os.admin.start_component --component sentinel

# Restart component
python -m obsidian_os.admin.restart_component --component interpreter
```

#### Component Health Management

```bash
# Force component health check
python -m obsidian_os.admin.force_health_check --component all

# Reset component taint status (emergency only)
python -m obsidian_os.admin.reset_taint --component warden --confirm

# Quarantine compromised component
python -m obsidian_os.admin.quarantine_component --component umbra
```

### Configuration Management

#### Configuration Updates

```bash
# Validate configuration changes
python -m obsidian_os.admin.validate_config --config-file config/system.yaml

# Apply configuration changes
python -m obsidian_os.admin.apply_config --config-file config/system.yaml

# Rollback configuration
python -m obsidian_os.admin.rollback_config --version previous
```

#### Configuration Backup

```bash
# Create configuration backup
python -m obsidian_os.backup.backup_config

# List available backups
python -m obsidian_os.backup.list_backups

# Restore from backup
python -m obsidian_os.backup.restore_config --backup-id 20241023_120000
```

### Log Management

#### Log Analysis

```bash
# Analyze system logs for patterns
python -m obsidian_os.logs.analyze_patterns --days 7

# Search for specific events
python -m obsidian_os.logs.search --pattern "ERROR" --component all

# Generate log summary
python -m obsidian_os.logs.daily_summary
```

#### Log Rotation and Cleanup

```bash
# Manual log rotation
python -m obsidian_os.logs.rotate_logs

# Clean old logs (older than 30 days)
python -m obsidian_os.logs.cleanup --days 30

# Archive logs
python -m obsidian_os.logs.archive --compress
```

## Monitoring and Alerting

### Dashboard Operations

#### Web Dashboard Management

```bash
# Restart web dashboard
python -m obsidian_os.dashboard.restart

# Update dashboard configuration
python -m obsidian_os.dashboard.update_config

# Generate dashboard reports
python -m obsidian_os.dashboard.generate_report --period weekly
```

#### Custom Monitoring

```bash
# Add custom metric
python -m obsidian_os.monitoring.add_metric --name custom_metric --type performance

# Create custom alert rule
python -m obsidian_os.monitoring.add_alert --metric response_time --threshold 2000

# Test alert system
python -m obsidian_os.monitoring.test_alerts
```

### Performance Optimization

#### Adaptive Fidelity Tuning

```bash
# Analyze fidelity effectiveness
python -m obsidian_os.optimization.analyze_fidelity

# Adjust fidelity thresholds
python -m obsidian_os.optimization.tune_fidelity --profile production

# Test fidelity changes
python -m obsidian_os.optimization.test_fidelity_changes
```

#### Resource Optimization

```bash
# Analyze resource usage patterns
python -m obsidian_os.optimization.analyze_resources

# Optimize cache configuration
python -m obsidian_os.optimization.optimize_cache

# Tune hardware acceleration
python -m obsidian_os.optimization.tune_hardware
```

## Maintenance Procedures

### Routine Maintenance

#### Weekly Maintenance

```bash
# Weekly system maintenance script
python -m obsidian_os.maintenance.weekly_maintenance

# Update threat signatures
python -m obsidian_os.security.update_signatures

# Optimize database
python -m obsidian_os.maintenance.optimize_database
```

#### Monthly Maintenance

```bash
# Monthly comprehensive check
python -m obsidian_os.maintenance.monthly_maintenance

# Update system components
python -m obsidian_os.maintenance.update_components

# Performance baseline update
python -m obsidian_os.maintenance.update_baseline
```

### System Updates

#### Update Process

```bash
# Check for updates
python -m obsidian_os.update.check_updates

# Download updates
python -m obsidian_os.update.download_updates

# Apply updates (with automatic rollback on failure)
python -m obsidian_os.update.apply_updates --auto-rollback

# Verify update success
python -m obsidian_os.update.verify_update
```

#### Rollback Procedures

```bash
# List available rollback points
python -m obsidian_os.rollback.list_snapshots

# Rollback to previous version
python -m obsidian_os.rollback.rollback --snapshot latest

# Verify rollback success
python -m obsidian_os.rollback.verify_rollback
```

## Emergency Procedures

### System Recovery

#### Emergency Shutdown

```bash
# Graceful emergency shutdown
python -m obsidian_os.emergency.graceful_shutdown

# Force shutdown (last resort)
python -m obsidian_os.emergency.force_shutdown

# Emergency component isolation
python -m obsidian_os.emergency.isolate_component --component <component_name>
```

#### Golden Image Recovery

```bash
# List available golden images
python -m obsidian_os.recovery.list_golden_images

# Restore from golden image
python -m obsidian_os.recovery.restore_golden_image --image latest_stable

# Verify recovery
python -m obsidian_os.recovery.verify_recovery
```

### Security Incidents

#### Compromise Response

```bash
# Initiate security lockdown
python -m obsidian_os.security.emergency_lockdown

# Isolate compromised components
python -m obsidian_os.security.isolate_compromised

# Generate security incident report
python -m obsidian_os.security.incident_report
```

#### Ten-Minute Covenant Activation

```bash
# Monitor active covenant deliberations
python -m obsidian_os.covenant.monitor_deliberations

# Review covenant decisions
python -m obsidian_os.covenant.review_decisions

# Emergency covenant override (requires authorization)
python -m obsidian_os.covenant.emergency_override --auth-token <token>
```

## Troubleshooting Guide

### Common Issues and Solutions

#### High Memory Usage

**Symptoms**: Memory usage > 90%, slow response times
**Diagnosis**:

```bash
python -m obsidian_os.diagnostics.memory_analysis
```

**Solutions**:

1. Restart memory-intensive components
2. Adjust cache sizes
3. Enable memory optimization mode

#### Component Communication Failures

**Symptoms**: Frame validation errors, consensus timeouts
**Diagnosis**:

```bash
python -m obsidian_os.diagnostics.communication_test
```

**Solutions**:

1. Restart affected components
2. Regenerate communication keys
3. Check network connectivity

#### Performance Degradation

**Symptoms**: Increased response times, reduced throughput
**Diagnosis**:

```bash
python -m obsidian_os.diagnostics.performance_analysis
```

**Solutions**:

1. Analyze adaptive fidelity settings
2. Check resource utilization
3. Review recent configuration changes

### Diagnostic Commands

#### System Diagnostics

```bash
# Comprehensive system diagnostic
python -m obsidian_os.diagnostics.full_system_check

# Component-specific diagnostics
python -m obsidian_os.diagnostics.component_check --component <name>

# Network diagnostics
python -m obsidian_os.diagnostics.network_check
```

#### Performance Diagnostics

```bash
# Performance profiling
python -m obsidian_os.diagnostics.profile_performance --duration 300

# Bottleneck analysis
python -m obsidian_os.diagnostics.bottleneck_analysis

# Resource leak detection
python -m obsidian_os.diagnostics.leak_detection
```

## Backup and Recovery

### Backup Procedures

#### System State Backup

```bash
# Create full system backup
python -m obsidian_os.backup.create_full_backup

# Create incremental backup
python -m obsidian_os.backup.create_incremental_backup

# Verify backup integrity
python -m obsidian_os.backup.verify_backup --backup-id <id>
```

#### Configuration Backup

```bash
# Backup configuration only
python -m obsidian_os.backup.backup_config

# Backup security keys (encrypted)
python -m obsidian_os.backup.backup_keys --encrypt

# Backup component states
python -m obsidian_os.backup.backup_component_states
```

### Recovery Procedures

#### System Recovery

```bash
# Restore from full backup
python -m obsidian_os.recovery.restore_full --backup-id <id>

# Restore configuration only
python -m obsidian_os.recovery.restore_config --backup-id <id>

# Selective component recovery
python -m obsidian_os.recovery.restore_component --component <name> --backup-id <id>
```

## Monitoring Integration

### External Monitoring Systems

#### Prometheus Integration

```yaml
# prometheus.yml configuration
scrape_configs:
  - job_name: "obsidian-os"
    static_configs:
      - targets: ["localhost:8081"]
    metrics_path: "/metrics"
    scrape_interval: 30s
```

#### Grafana Dashboard

Import the provided Grafana dashboard:

- Dashboard ID: `obsidian-os-system-overview.json`
- Includes: System health, performance metrics, security status

### Log Aggregation

#### ELK Stack Integration

```yaml
# logstash.conf
input {
file {
path => "/opt/obsidian-os/logs/*.log"
type => "obsidian-os"
}
}

filter {
if [type] == "obsidian-os" {
grok {
match => { "message" => "%{TIMESTAMP_ISO8601:timestamp} - %{DATA:component} - %{LOGLEVEL:level} - %{GREEDYDATA:message}" }
}
}
}

output {
elasticsearch {
hosts => ["localhost:9200"]
index => "obsidian-os-%{+YYYY.MM.dd}"
}
}
```

## Security Operations

### Access Control

#### User Management

```bash
# Add new operator
python -m obsidian_os.admin.add_user --username operator1 --role operator

# Modify user permissions
python -m obsidian_os.admin.modify_user --username operator1 --permissions read,monitor

# Remove user access
python -m obsidian_os.admin.remove_user --username operator1
```

#### Audit Procedures

```bash
# Generate security audit report
python -m obsidian_os.security.audit_report --period monthly

# Review access logs
python -m obsidian_os.security.review_access_logs --days 7

# Check for unauthorized access attempts
python -m obsidian_os.security.check_unauthorized_access
```

### Compliance

#### Regulatory Compliance

```bash
# Generate compliance report
python -m obsidian_os.compliance.generate_report --standard SOC2

# Export audit logs
python -m obsidian_os.compliance.export_audit_logs --format json

# Validate compliance controls
python -m obsidian_os.compliance.validate_controls
```

## Contact and Support

### Emergency Contacts

- **System Administrator**: [admin@your-org.com]
- **Security Team**: [security@your-org.com]
- **On-Call Engineer**: [oncall@your-org.com]

### Support Procedures

1. **Level 1**: Check this operations manual
2. **Level 2**: Run diagnostic commands
3. **Level 3**: Contact system administrator
4. **Level 4**: Escalate to development team

### Documentation Updates

This manual should be updated whenever:

- New procedures are implemented
- Configuration changes are made
- Security policies are updated
- System components are modified

Last Updated: October 23, 2025
Version: 1.0.0
