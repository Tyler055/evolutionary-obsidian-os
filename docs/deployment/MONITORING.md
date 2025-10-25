# ObsidianOS Monitoring Guide

## Monitoring Overview

ObsidianOS includes comprehensive monitoring capabilities to track system health, performance, security, and evolution metrics. The monitoring system provides real-time dashboards, alerting, and historical analysis to ensure optimal system operation.

## Monitoring Architecture

### Monitoring Components

1. **Metrics Collection**: Gathers performance and health data from all components
2. **Real-time Dashboard**: Provides live system status visualization
3. **Alerting System**: Sends notifications for critical events and thresholds
4. **Historical Analysis**: Stores and analyzes long-term trends
5. **Audit Trail**: Maintains immutable logs of all system activities

### Data Flow

```
Components → Metrics Collector → Time Series DB → Dashboard/Alerts
     ↓
Audit Logger → Audit DB → Compliance Reports
```

## Key Metrics

### System Performance Metrics

#### Latency Metrics

```bash
# View current latency statistics
python -m obsidian_os.monitoring.latency_stats

# Monitor real-time latency
python -m obsidian_os.monitoring.latency_monitor --live

# Generate latency report
python -m obsidian_os.monitoring.latency_report --period 24h
```

**Key Latency Indicators:**

- P50, P95, P99 response times
- Component-specific latency breakdown
- End-to-end request processing time
- Cache hit/miss impact on latency

#### Throughput Metrics

```bash
# Check system throughput
python -m obsidian_os.monitoring.throughput_stats

# Monitor requests per second
python -m obsidian_os.monitoring.rps_monitor

# Analyze throughput trends
python -m obsidian_os.monitoring.throughput_analysis --period 7d
```

**Key Throughput Indicators:**

- Requests per second (RPS)
- Successful vs failed requests
- Component processing capacity
- Queue depths and processing rates

#### Resource Utilization

```bash
# Monitor CPU usage
python -m obsidian_os.monitoring.cpu_monitor

# Check memory utilization
python -m obsidian_os.monitoring.memory_monitor

# Monitor disk I/O
python -m obsidian_os.monitoring.disk_monitor

# Network utilization
python -m obsidian_os.monitoring.network_monitor
```

**Key Resource Indicators:**

- CPU utilization per component
- Memory usage and allocation patterns
- Disk I/O rates and queue depths
- Network bandwidth utilization

### Energy and Efficiency Metrics

#### Energy Consumption

```bash
# Track energy usage
python -m obsidian_os.monitoring.energy_tracker

# Component energy breakdown
python -m obsidian_os.monitoring.energy_breakdown

# Energy efficiency analysis
python -m obsidian_os.monitoring.energy_efficiency --period 24h
```

**Key Energy Indicators:**

- Joules per query by component
- Power consumption trends
- Energy efficiency ratios
- Thermal impact measurements

#### Adaptive Fidelity Performance

```bash
# Monitor fidelity adjustments
python -m obsidian_os.monitoring.fidelity_monitor

# Fidelity vs accuracy analysis
python -m obsidian_os.monitoring.fidelity_analysis

# Resource savings from adaptive fidelity
python -m obsidian_os.monitoring.fidelity_savings
```

**Key Fidelity Indicators:**

- Fidelity level distributions
- Accuracy maintenance rates
- Resource savings achieved
- Model switching frequency

### Security Metrics

#### Taint Detection

```bash
# Monitor taint levels
python -m obsidian_os.monitoring.taint_monitor

# Taint detection accuracy
python -m obsidian_os.monitoring.taint_accuracy

# Security incident tracking
python -m obsidian_os.monitoring.security_incidents
```

**Key Security Indicators:**

- Component taint levels
- Taint detection accuracy (false positives/negatives)
- Security incident frequency
- Quarantine and recovery events

#### Consensus Health

```bash
# Monitor Bridger consensus
python -m obsidian_os.monitoring.consensus_monitor

# Consensus performance metrics
python -m obsidian_os.monitoring.consensus_performance

# Byzantine fault detection
python -m obsidian_os.monitoring.byzantine_detection
```

**Key Consensus Indicators:**

- Consensus success rates
- Voting participation rates
- Byzantine fault occurrences
- Consensus timing metrics

#### Cryptographic Operations

```bash
# Monitor key rotation
python -m obsidian_os.monitoring.key_rotation_status

# Attestation health
python -m obsidian_os.monitoring.attestation_health

# Cryptographic performance
python -m obsidian_os.monitoring.crypto_performance
```

**Key Cryptographic Indicators:**

- Key rotation frequency and success
- Attestation validation rates
- Cryptographic operation latency
- Certificate expiration tracking

### Evolution Metrics

#### Model Performance

```bash
# Monitor model drift
python -m obsidian_os.monitoring.model_drift

# Evolution pipeline status
python -m obsidian_os.monitoring.evolution_pipeline

# Deployment success rates
python -m obsidian_os.monitoring.deployment_success
```

**Key Evolution Indicators:**

- KL divergence from baseline models
- Evolution cycle completion rates
- Deployment success/failure rates
- Rollback frequency and causes

#### Self-Improvement Tracking

```bash
# Track performance improvements
python -m obsidian_os.monitoring.improvement_tracking

# Evolution ROI analysis
python -m obsidian_os.monitoring.evolution_roi

# Safety constraint compliance
python -m obsidian_os.monitoring.safety_compliance
```

**Key Improvement Indicators:**

- Performance improvement trends
- Resource efficiency gains
- Safety constraint violations
- Evolution pipeline efficiency

## Real-time Dashboard

### Starting the Dashboard

```bash
# Start web-based dashboard
python -m obsidian_os.monitoring.dashboard --port 8080

# Start terminal-based dashboard
python -m obsidian_os.monitoring.terminal_dashboard

# Start minimal status display
python -m obsidian_os.monitoring.status_display
```

### Dashboard Sections

#### 1. System Overview

- Overall system health status
- Component availability matrix
- Current performance summary
- Active alerts and warnings

#### 2. Performance Metrics

- Real-time latency graphs
- Throughput trends
- Resource utilization charts
- Energy consumption tracking

#### 3. Security Status

- Taint level indicators
- Consensus health status
- Security incident timeline
- Threat assessment levels

#### 4. Evolution Pipeline

- Current evolution status
- Model deployment progress
- Performance improvement trends
- Safety constraint monitoring

#### 5. Component Details

- Individual component health
- Component-specific metrics
- Communication flow visualization
- Resource allocation per component

### Dashboard Configuration

```yaml
# ~/.obsidian_os/config/dashboard.yaml
dashboard:
  refresh_interval: 5 # seconds
  theme: "dark" # dark, light, auto

  # Enabled sections
  sections:
    system_overview: true
    performance: true
    security: true
    evolution: true
    components: true

  # Chart settings
  charts:
    time_window: "1h" # 1h, 6h, 24h, 7d
    update_frequency: "5s" # 1s, 5s, 30s, 1m

  # Alert display
  alerts:
    show_resolved: false
    max_displayed: 20
    auto_refresh: true
```

## Alerting System

### Alert Configuration

```yaml
# ~/.obsidian_os/config/alerts.yaml
alerting:
  # Alert channels
  channels:
    console:
      enabled: true
      level: WARNING

    email:
      enabled: false
      smtp_server: "smtp.example.com"
      smtp_port: 587
      username: "alerts@example.com"
      password: "${SMTP_PASSWORD}"
      recipients: ["admin@example.com"]

    webhook:
      enabled: false
      url: "https://hooks.example.com/obsidian"
      headers:
        Authorization: "Bearer ${WEBHOOK_TOKEN}"

    slack:
      enabled: false
      webhook_url: "${SLACK_WEBHOOK_URL}"
      channel: "#obsidian-alerts"

  # Alert rules
  rules:
    # Critical alerts
    system_failure:
      condition: "system_health < 0.5"
      severity: CRITICAL
      cooldown: 300 # seconds

    consensus_failure:
      condition: "consensus_success_rate < 0.8"
      severity: CRITICAL
      cooldown: 60

    security_breach:
      condition: "threat_level >= 0.8"
      severity: CRITICAL
      cooldown: 0 # No cooldown for security

    # Warning alerts
    high_latency:
      condition: "p95_latency > 500" # milliseconds
      severity: WARNING
      cooldown: 300

    resource_exhaustion:
      condition: "cpu_usage > 90 OR memory_usage > 90"
      severity: WARNING
      cooldown: 180

    taint_detection:
      condition: "max_taint_level > 0.5"
      severity: WARNING
      cooldown: 120

    # Info alerts
    evolution_completion:
      condition: "evolution_cycle_completed == true"
      severity: INFO
      cooldown: 3600

    component_restart:
      condition: "component_restart_event == true"
      severity: INFO
      cooldown: 60
```

### Managing Alerts

```bash
# View active alerts
python -m obsidian_os.monitoring.alerts --active

# View alert history
python -m obsidian_os.monitoring.alerts --history --period 24h

# Acknowledge alert
python -m obsidian_os.monitoring.alerts --ack --id <alert_id>

# Silence alert temporarily
python -m obsidian_os.monitoring.alerts --silence --id <alert_id> --duration 1h

# Test alert channels
python -m obsidian_os.monitoring.alerts --test-channels
```

## Historical Analysis

### Data Retention

```yaml
# Data retention configuration
retention:
  # Raw metrics (high resolution)
  raw_metrics:
    duration: "24h"
    resolution: "1s"

  # Aggregated metrics (medium resolution)
  hourly_aggregates:
    duration: "30d"
    resolution: "1m"

  # Long-term trends (low resolution)
  daily_aggregates:
    duration: "1y"
    resolution: "1h"

  # Audit logs (compliance)
  audit_logs:
    duration: "7y" # Regulatory compliance
    compression: true
    encryption: true
```

### Generating Reports

```bash
# Performance report
python -m obsidian_os.reports.performance --period 7d --format pdf

# Security report
python -m obsidian_os.reports.security --period 30d --format html

# Evolution report
python -m obsidian_os.reports.evolution --period 90d --format json

# Custom report
python -m obsidian_os.reports.custom --config custom_report.yaml
```

### Trend Analysis

```bash
# Analyze performance trends
python -m obsidian_os.analysis.performance_trends --period 30d

# Security trend analysis
python -m obsidian_os.analysis.security_trends --period 90d

# Resource utilization trends
python -m obsidian_os.analysis.resource_trends --period 7d

# Predictive analysis
python -m obsidian_os.analysis.predictive --metric latency --horizon 24h
```

## Audit and Compliance

### Audit Trail

```bash
# View audit trail
python -m obsidian_os.audit.view_trail --period 24h

# Search audit logs
python -m obsidian_os.audit.search --query "component_restart"

# Export audit logs
python -m obsidian_os.audit.export --period 30d --format json

# Verify audit integrity
python -m obsidian_os.audit.verify_integrity
```

### Compliance Reporting

```bash
# Generate compliance report
python -m obsidian_os.compliance.generate_report --standard SOC2

# Security compliance check
python -m obsidian_os.compliance.security_check

# Data retention compliance
python -m obsidian_os.compliance.retention_check

# Export for external audit
python -m obsidian_os.compliance.export_for_audit --period 1y
```

## Performance Optimization

### Monitoring Performance Impact

```bash
# Monitor monitoring overhead
python -m obsidian_os.monitoring.overhead_analysis

# Optimize metrics collection
python -m obsidian_os.monitoring.optimize_collection

# Reduce monitoring footprint
python -m obsidian_os.monitoring.reduce_footprint --target 5%
```

### Scaling Monitoring

```bash
# Scale metrics collection
python -m obsidian_os.monitoring.scale --nodes 3

# Distribute monitoring load
python -m obsidian_os.monitoring.distribute_load

# Optimize storage usage
python -m obsidian_os.monitoring.optimize_storage
```

## Integration with External Systems

### Prometheus Integration

```yaml
# Prometheus configuration
prometheus:
  enabled: true
  port: 9090
  metrics_path: "/metrics"

  # Metric labels
  labels:
    instance: "obsidian-os-1"
    environment: "production"

  # Custom metrics
  custom_metrics:
    - name: "obsidian_component_health"
      type: "gauge"
      help: "Component health status"

    - name: "obsidian_consensus_duration"
      type: "histogram"
      help: "Consensus operation duration"
```

### Grafana Dashboards

```bash
# Export Grafana dashboard
python -m obsidian_os.monitoring.export_grafana_dashboard

# Import dashboard templates
python -m obsidian_os.monitoring.import_grafana_templates

# Update dashboard configuration
python -m obsidian_os.monitoring.update_grafana_config
```

### ELK Stack Integration

```yaml
# Elasticsearch configuration
elasticsearch:
  enabled: true
  hosts: ["localhost:9200"]
  index_pattern: "obsidian-logs-%Y.%m.%d"

  # Log shipping
  logstash:
    enabled: true
    host: "localhost:5044"

  # Kibana dashboards
  kibana:
    enabled: true
    dashboard_import: true
```

## Troubleshooting Monitoring Issues

### Common Issues

1. **High Monitoring Overhead**

   ```bash
   # Reduce collection frequency
   python -m obsidian_os.monitoring.reduce_frequency

   # Disable non-essential metrics
   python -m obsidian_os.monitoring.disable_metrics --non-essential
   ```

2. **Missing Metrics**

   ```bash
   # Restart metrics collection
   python -m obsidian_os.monitoring.restart_collection

   # Verify component instrumentation
   python -m obsidian_os.monitoring.verify_instrumentation
   ```

3. **Alert Fatigue**

   ```bash
   # Tune alert thresholds
   python -m obsidian_os.monitoring.tune_thresholds --auto

   # Implement alert correlation
   python -m obsidian_os.monitoring.enable_correlation
   ```

4. **Storage Issues**

   ```bash
   # Clean old metrics data
   python -m obsidian_os.monitoring.cleanup_old_data

   # Compress historical data
   python -m obsidian_os.monitoring.compress_historical
   ```

## Best Practices

### 1. Monitoring Strategy

- Monitor what matters: Focus on business-critical metrics
- Set appropriate alert thresholds to avoid noise
- Use tiered alerting (info → warning → critical)
- Implement alert correlation to reduce fatigue

### 2. Performance Considerations

- Balance monitoring detail with system overhead
- Use sampling for high-frequency metrics
- Implement efficient data retention policies
- Optimize dashboard queries for performance

### 3. Security and Compliance

- Encrypt sensitive monitoring data
- Implement proper access controls for monitoring systems
- Maintain audit trails for monitoring configuration changes
- Regular backup of monitoring configuration and data

### 4. Operational Excellence

- Regularly review and update monitoring configuration
- Test alerting channels and escalation procedures
- Document monitoring procedures and runbooks
- Train team members on monitoring tools and procedures
