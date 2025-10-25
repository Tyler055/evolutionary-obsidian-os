# ObsidianOS Operations Manual

## System Administration

### Daily Operations

#### 1. System Health Monitoring

```bash
# Check overall system status
python -m obsidian_os.utils.status --detailed

# Monitor component health
python -m obsidian_os.monitoring.health_dashboard

# View system metrics
python -m obsidian_os.monitoring.metrics_summary
```

#### 2. Log Management

```bash
# View system logs
tail -f ~/.obsidian_os/logs/system.log

# Check component-specific logs
tail -f ~/.obsidian_os/logs/components/super_ai_alpha.log
tail -f ~/.obsidian_os/logs/components/bridger.log

# Rotate logs (automated daily)
python -m obsidian_os.utils.log_rotation
```

#### 3. Performance Monitoring

```bash
# Check energy consumption
python -m obsidian_os.monitoring.energy_tracker --summary

# Monitor latency metrics
python -m obsidian_os.monitoring.latency_profiler --report

# View cache performance
python -m obsidian_os.monitoring.cache_stats
```

### Weekly Operations

#### 1. System Maintenance

```bash
# Update system components
python -m obsidian_os.maintenance.update_check

# Clean temporary files
python -m obsidian_os.maintenance.cleanup

# Optimize cache storage
python -m obsidian_os.maintenance.cache_optimization
```

#### 2. Security Audits

```bash
# Run security audit
python -m obsidian_os.security.audit --comprehensive

# Check key rotation status
python -m obsidian_os.security.key_status

# Validate consensus health
python -m obsidian_os.security.consensus_health
```

#### 3. Performance Analysis

```bash
# Generate performance report
python -m obsidian_os.reports.performance_weekly

# Analyze model drift
python -m obsidian_os.evolution.drift_analysis

# Review evolution pipeline
python -m obsidian_os.evolution.pipeline_status
```

### Monthly Operations

#### 1. System Backup

```bash
# Create system backup
python -m obsidian_os.backup.create_backup --full

# Verify backup integrity
python -m obsidian_os.backup.verify_backup

# Test restore procedure
python -m obsidian_os.backup.test_restore --dry-run
```

#### 2. Configuration Review

```bash
# Review configuration changes
python -m obsidian_os.config.review_changes

# Validate configuration integrity
python -m obsidian_os.config.validate

# Update configuration if needed
python -m obsidian_os.config.update_wizard
```

## Component Management

### Starting and Stopping Components

#### 1. Individual Component Control

```bash
# Start specific component
python -m obsidian_os.components.start --component sentinel

# Stop specific component
python -m obsidian_os.components.stop --component sentinel

# Restart component
python -m obsidian_os.components.restart --component sentinel

# Check component status
python -m obsidian_os.components.status --component sentinel
```

#### 2. Tier-based Control

```bash
# Start all Tier 1 components
python -m obsidian_os.tiers.start --tier 1

# Stop all relay components
python -m obsidian_os.tiers.stop --tier relay

# Restart core governance
python -m obsidian_os.tiers.restart --tier core
```

#### 3. Emergency Procedures

```bash
# Emergency shutdown
python -m obsidian_os.emergency.shutdown --immediate

# Safe mode startup
python -m obsidian_os.emergency.safe_mode

# Component quarantine
python -m obsidian_os.emergency.quarantine --component <name>
```

### Component Health Management

#### 1. Health Checks

```bash
# Comprehensive health check
python -m obsidian_os.health.check_all

# Component-specific health
python -m obsidian_os.health.check --component bridger

# Automated health monitoring
python -m obsidian_os.health.monitor --continuous
```

#### 2. Taint Detection and Management

```bash
# Check taint levels
python -m obsidian_os.security.taint_status

# Manual taint assessment
python -m obsidian_os.security.assess_taint --component <name>

# Taint recovery procedures
python -m obsidian_os.security.taint_recovery --component <name>
```

## Security Operations

### Cryptographic Key Management

#### 1. Key Rotation

```bash
# Manual key rotation
python -m obsidian_os.security.rotate_keys --all

# Component-specific rotation
python -m obsidian_os.security.rotate_keys --component bridger

# Emergency key rotation
python -m obsidian_os.security.emergency_rotation
```

#### 2. Attestation Management

```bash
# Verify component attestations
python -m obsidian_os.security.verify_attestations

# Renew attestation certificates
python -m obsidian_os.security.renew_attestations

# Revoke compromised attestations
python -m obsidian_os.security.revoke_attestation --component <name>
```

### Consensus Operations

#### 1. Bridger Management

```bash
# Check Bridger consensus status
python -m obsidian_os.bridger.consensus_status

# Force consensus reset
python -m obsidian_os.bridger.reset_consensus

# Add new Bridger node
python -m obsidian_os.bridger.add_node

# Remove compromised node
python -m obsidian_os.bridger.remove_node --node <id>
```

#### 2. Threat Response

```bash
# View current threat levels
python -m obsidian_os.security.threat_status

# Manual threat assessment
python -m obsidian_os.security.assess_threat --target <component>

# Escalate threat level
python -m obsidian_os.security.escalate_threat --level high
```

## Performance Management

### Adaptive Fidelity Control

#### 1. Fidelity Monitoring

```bash
# Check current fidelity levels
python -m obsidian_os.fidelity.status

# Adjust fidelity thresholds
python -m obsidian_os.fidelity.adjust --threshold 0.85

# Reset to default fidelity
python -m obsidian_os.fidelity.reset_defaults
```

#### 2. Resource Optimization

```bash
# Optimize resource allocation
python -m obsidian_os.resources.optimize

# Check resource utilization
python -m obsidian_os.resources.utilization

# Adjust resource limits
python -m obsidian_os.resources.set_limits --memory 16GB --cpu 8
```

### Cache Management

#### 1. Cache Operations

```bash
# View cache statistics
python -m obsidian_os.cache.stats

# Clear specific cache tier
python -m obsidian_os.cache.clear --tier L1

# Optimize cache allocation
python -m obsidian_os.cache.optimize

# Rebuild cache indices
python -m obsidian_os.cache.rebuild_indices
```

#### 2. Prefetch Management

```bash
# Check prefetch performance
python -m obsidian_os.prefetch.performance

# Adjust prefetch aggressiveness
python -m obsidian_os.prefetch.adjust --level conservative

# Clear prefetch queue
python -m obsidian_os.prefetch.clear_queue
```

## Evolution Management

### Model Evolution

#### 1. Evolution Pipeline Control

```bash
# Check evolution status
python -m obsidian_os.evolution.status

# Pause evolution pipeline
python -m obsidian_os.evolution.pause

# Resume evolution pipeline
python -m obsidian_os.evolution.resume

# Force evolution cycle
python -m obsidian_os.evolution.force_cycle
```

#### 2. Model Deployment

```bash
# List pending model updates
python -m obsidian_os.evolution.pending_updates

# Approve model deployment
python -m obsidian_os.evolution.approve_deployment --model <id>

# Rollback to previous model
python -m obsidian_os.evolution.rollback --component <name>

# Create golden image snapshot
python -m obsidian_os.evolution.create_golden_image
```

### Safety Protocols

#### 1. Ten-Minute Covenant

```bash
# Check covenant status
python -m obsidian_os.covenant.status

# View active deliberations
python -m obsidian_os.covenant.active_deliberations

# Manual covenant trigger (testing only)
python -m obsidian_os.covenant.test_trigger --dry-run
```

#### 2. Recovery Operations

```bash
# Restore from golden image
python -m obsidian_os.recovery.restore_golden_image

# Partial system recovery
python -m obsidian_os.recovery.partial_restore --component <name>

# Emergency recovery mode
python -m obsidian_os.recovery.emergency_mode
```

## Monitoring and Alerting

### System Monitoring

#### 1. Real-time Monitoring

```bash
# Start monitoring dashboard
python -m obsidian_os.monitoring.dashboard

# Enable real-time alerts
python -m obsidian_os.monitoring.alerts --enable

# Configure alert thresholds
python -m obsidian_os.monitoring.configure_alerts
```

#### 2. Metrics Collection

```bash
# Export metrics for external systems
python -m obsidian_os.monitoring.export_metrics --format prometheus

# Generate custom reports
python -m obsidian_os.monitoring.custom_report --template performance

# Archive historical metrics
python -m obsidian_os.monitoring.archive_metrics
```

### Log Analysis

#### 1. Log Processing

```bash
# Search logs for patterns
python -m obsidian_os.logs.search --pattern "consensus failure"

# Analyze error patterns
python -m obsidian_os.logs.analyze_errors

# Generate log summary
python -m obsidian_os.logs.summarize --period 24h
```

#### 2. Audit Trail

```bash
# View audit trail
python -m obsidian_os.audit.view_trail

# Export audit logs
python -m obsidian_os.audit.export --format json

# Verify audit integrity
python -m obsidian_os.audit.verify_integrity
```

## Maintenance Procedures

### Scheduled Maintenance

#### 1. System Updates

```bash
# Check for system updates
python -m obsidian_os.updates.check

# Download updates
python -m obsidian_os.updates.download

# Apply updates (requires maintenance window)
python -m obsidian_os.updates.apply --scheduled

# Verify update success
python -m obsidian_os.updates.verify
```

#### 2. Database Maintenance

```bash
# Optimize database
python -m obsidian_os.database.optimize

# Vacuum database
python -m obsidian_os.database.vacuum

# Rebuild indices
python -m obsidian_os.database.rebuild_indices

# Check database integrity
python -m obsidian_os.database.integrity_check
```

### Emergency Procedures

#### 1. System Recovery

```bash
# Emergency shutdown sequence
python -m obsidian_os.emergency.shutdown --force

# Boot into safe mode
python -m obsidian_os.emergency.safe_boot

# Restore from backup
python -m obsidian_os.emergency.restore_backup --latest

# Validate system after recovery
python -m obsidian_os.emergency.post_recovery_check
```

#### 2. Component Isolation

```bash
# Isolate compromised component
python -m obsidian_os.emergency.isolate --component <name>

# Replace component with backup
python -m obsidian_os.emergency.replace_component --component <name>

# Verify isolation effectiveness
python -m obsidian_os.emergency.verify_isolation
```

## Best Practices

### 1. Regular Maintenance Schedule

- **Daily**: Health checks, log review, performance monitoring
- **Weekly**: Security audits, cache optimization, system cleanup
- **Monthly**: Full backups, configuration review, evolution analysis
- **Quarterly**: Comprehensive security assessment, disaster recovery testing

### 2. Security Guidelines

- Always verify component attestations before major operations
- Monitor taint levels continuously
- Rotate keys according to schedule
- Maintain audit trail for all administrative actions

### 3. Performance Optimization

- Monitor adaptive fidelity effectiveness
- Optimize cache hit rates
- Balance resource allocation across components
- Track evolution pipeline efficiency

### 4. Change Management

- Test all changes in isolated environment first
- Maintain rollback procedures for all modifications
- Document all configuration changes
- Verify system stability after changes
