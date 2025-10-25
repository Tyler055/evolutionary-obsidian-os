# ObsidianOS Configuration Guide

## Configuration Overview

ObsidianOS uses a hierarchical configuration system with YAML files for different aspects of the system. Configuration files are located in `~/.obsidian_os/config/` and can be modified to customize system behavior.

## Configuration Files Structure

```
~/.obsidian_os/config/
├── system.yaml           # Core system settings
├── components.yaml       # AI component configuration
├── network.yaml          # Communication and networking
├── security.yaml         # Security and cryptographic settings
├── performance.yaml      # Performance and optimization
├── evolution.yaml        # Evolution pipeline settings
└── monitoring.yaml       # Monitoring and alerting
```

## Core System Configuration

### system.yaml

```yaml
# Core System Settings
system:
  # Basic system parameters
  name: "ObsidianOS-Instance"
  version: "1.0.0"
  log_level: INFO # DEBUG, INFO, WARNING, ERROR, CRITICAL
  max_components: 12 # Maximum number of AI components
  startup_timeout: 300 # Startup timeout in seconds
  shutdown_timeout: 60 # Graceful shutdown timeout

  # Resource management
  resource_management:
    enabled: true
    auto_scaling: true
    resource_monitoring_interval: 30 # seconds

  # System directories
  directories:
    data_dir: "~/.obsidian_os/data"
    logs_dir: "~/.obsidian_os/logs"
    cache_dir: "~/.obsidian_os/cache"
    backup_dir: "~/.obsidian_os/backups"

  # Backup settings
  backup:
    enabled: true
    interval_hours: 24
    retention_days: 30
    compression: true
```

### Environment-Specific Overrides

```yaml
# Development environment
development:
  log_level: DEBUG
  startup_timeout: 600
  backup:
    enabled: false

# Production environment
production:
  log_level: WARNING
  max_components: 16
  backup:
    interval_hours: 6
    retention_days: 90

# Testing environment
testing:
  log_level: DEBUG
  max_components: 6
  startup_timeout: 120
```

## Component Configuration

### components.yaml

```yaml
# Super AI Configuration
super_ai:
  alpha:
    # Logic Director settings
    enabled: true
    prediction_depth: 5 # Steps ahead for predictive analysis
    efficiency_target: 0.85 # Target efficiency ratio
    reaction_time_ms: 100 # Maximum reaction time
    isolation_boundary: strict # strict, moderate, relaxed

    # Resource allocation
    cpu_cores: 2
    memory_gb: 4
    priority: high

  omega:
    # Stability Director settings
    enabled: true
    risk_threshold: 0.2 # Risk assessment threshold
    evolution_rate: 0.1 # Rate of evolutionary changes
    reflection_depth: 10 # Strategic analysis depth

    # Resource allocation
    cpu_cores: 2
    memory_gb: 4
    priority: high

# Bridger Configuration
bridger:
  enabled: true
  nodes: 3 # Number of Bridger nodes
  consensus_threshold: 0.67 # 2/3 majority requirement
  consensus_timeout: 30 # Consensus timeout in seconds

  # Threat assessment levels
  threat_levels:
    low: 0.1
    medium: 0.5
    high: 0.8

  # Byzantine fault tolerance
  byzantine_tolerance: 1 # Number of Byzantine faults to tolerate

  # Resource allocation per node
  cpu_cores: 1
  memory_gb: 2
  priority: critical

# Specialized AI Components
specialized_components:
  sentinel:
    enabled: true
    monitoring_interval: 1.0 # seconds
    input_buffer_size: 1024
    intent_extraction_depth: 3
    cpu_cores: 1
    memory_gb: 1

  interpreter:
    enabled: true
    context_window: 4096
    language_models: ["en", "es", "fr", "de"]
    understanding_depth: 5
    cpu_cores: 1
    memory_gb: 2

  architect:
    enabled: true
    max_concurrent_tasks: 10
    task_queue_size: 100
    orchestration_depth: 7
    cpu_cores: 2
    memory_gb: 2

  warden:
    enabled: true
    security_level: high # low, medium, high, critical
    access_control_strict: true
    audit_all_actions: true
    cpu_cores: 1
    memory_gb: 1

  chronicler:
    enabled: true
    retention_days: 90
    compression_enabled: true
    indexing_enabled: true
    cpu_cores: 1
    memory_gb: 3

  umbra:
    enabled: true
    learning_rate: 0.01
    adaptation_speed: moderate # slow, moderate, fast
    governance_strictness: high
    cpu_cores: 1
    memory_gb: 2

# Persona Interface
persona:
  enabled: true
  max_sessions: 100
  session_timeout: 3600 # seconds
  context_retention: 24 # hours
  response_timeout: 30 # seconds
  cpu_cores: 2
  memory_gb: 3
```

## Network and Communication Configuration

### network.yaml

```yaml
# Relay Network Configuration
relay_network:
  enabled: true
  nodes: 6 # Number of relay nodes
  model_size_limit: 10000000 # 10M parameters max per micro-model
  entropy_variation: 0.2 # Routing entropy variation
  load_balancing: round_robin # round_robin, least_connections, weighted

  # Node configuration
  node_config:
    cpu_cores: 1
    memory_gb: 1
    model_cache_mb: 256
    prediction_timeout: 5 # seconds

# Binary Communication Protocol
communication:
  protocol_version: "1.0"
  frame_size: 64 # bytes
  max_frame_queue: 1000
  frame_timeout: 10 # seconds

  # Encryption settings
  encryption:
    algorithm: "AES-256-GCM"
    key_rotation_interval: 3600 # seconds

  # Compression
  compression:
    enabled: true
    algorithm: "lz4" # lz4, gzip, zstd
    threshold_bytes: 128

  # Quality of Service
  qos:
    priority_levels: 4
    bandwidth_limit_mbps: 100
    latency_target_ms: 10

# Network Security
network_security:
  mutual_attestation: true
  frame_validation: strict # strict, moderate, relaxed
  replay_protection: true
  rate_limiting:
    enabled: true
    max_frames_per_second: 1000
    burst_size: 100

# Caching Configuration
caching:
  # L0 Cache (In-memory prefetch)
  l0_cache:
    enabled: true
    size_mb: 64
    ttl_seconds: 60
    eviction_policy: "LRU"

  # L1 Cache (Session cache)
  l1_cache:
    enabled: true
    size_mb: 256
    ttl_seconds: 3600
    eviction_policy: "LRU"
    persistence: false

  # L2 Cache (Long-term encrypted cache)
  l2_cache:
    enabled: true
    size_gb: 4
    ttl_seconds: 86400 # 24 hours
    eviction_policy: "LFU"
    persistence: true
    encryption: true
    compression: true
```

## Security Configuration

### security.yaml

```yaml
# Cryptographic Settings
cryptography:
  # Key management
  key_management:
    algorithm: "RSA-4096"
    threshold_shares: 5
    threshold_required: 3
    key_rotation_interval: 3600 # seconds
    key_backup_enabled: true

  # Digital signatures
  signatures:
    algorithm: "ECDSA-P384"
    hash_function: "SHA-384"

  # Symmetric encryption
  symmetric_encryption:
    algorithm: "AES-256-GCM"
    key_derivation: "PBKDF2"
    iterations: 100000

# Attestation System
attestation:
  enabled: true
  certificate_validity_days: 30
  auto_renewal: true
  renewal_threshold_days: 7

  # Attestation chain
  chain_validation: strict # strict, moderate, relaxed
  revocation_checking: true

# Taint Detection
taint_detection:
  enabled: true
  threshold: 0.3 # Taint level threshold
  monitoring_interval: 10 # seconds

  # Detection algorithms
  algorithms:
    statistical_anomaly: true
    behavioral_analysis: true
    integrity_checking: true

  # Response actions
  response:
    quarantine_threshold: 0.7
    escalation_threshold: 0.9
    auto_recovery: true

# Ten-Minute Covenant Protocol
covenant:
  enabled: true
  deliberation_timeout: 600 # 10 minutes in seconds

  # Voting requirements
  voting:
    unanimous_required: true
    tainted_exclusion: true
    external_authorization: true

  # Reflection sandbox
  reflection_sandbox:
    enabled: true
    isolation_level: maximum
    resource_limits:
      cpu_percent: 10
      memory_mb: 512
      timeout_seconds: 600

# Access Control
access_control:
  # Component isolation
  isolation:
    tier_boundaries: strict
    communication_channels: encrypted
    privilege_separation: true

  # Audit logging
  audit:
    enabled: true
    log_all_access: true
    retention_days: 365
    tamper_protection: true
```

## Performance Configuration

### performance.yaml

```yaml
# Adaptive Fidelity System
adaptive_fidelity:
  enabled: true

  # Dynamic model scaling
  model_scaling:
    mixture_of_experts: true
    early_exit_networks: true
    variable_precision: true
    conditional_computation: true

  # Confidence thresholds
  confidence_thresholds:
    low_fidelity: 0.6
    medium_fidelity: 0.8
    high_fidelity: 0.95

  # Performance targets
  targets:
    accuracy_threshold: 0.95 # Minimum accuracy to maintain
    latency_target_ms: 100 # Target response time
    energy_efficiency: 0.8 # Energy efficiency target

# Resource Management
resource_management:
  # Hardware awareness
  hardware_awareness:
    enabled: true
    accelerator_detection: true
    thermal_monitoring: true

  # Dynamic scaling
  dynamic_scaling:
    voltage_frequency_scaling: true
    core_allocation: dynamic # static, dynamic, adaptive
    memory_management: adaptive

  # Resource limits
  limits:
    max_cpu_percent: 80
    max_memory_percent: 75
    max_disk_io_mbps: 500
    max_network_mbps: 100

# Prefetch and Speculation
prefetch:
  enabled: true
  aggressiveness: moderate # conservative, moderate, aggressive

  # Speculative execution
  speculative_execution:
    enabled: true
    sandbox_isolation: true
    max_speculation_depth: 3
    timeout_seconds: 5

  # Prefetch strategies
  strategies:
    user_pattern_learning: true
    statistical_prediction: true
    context_based_prefetch: true

# Performance Monitoring
monitoring:
  # Metrics collection
  metrics:
    energy_consumption: true
    latency_tracking: true
    cache_performance: true
    model_drift: true

  # Sampling rates
  sampling:
    high_frequency_ms: 100 # For critical metrics
    medium_frequency_ms: 1000 # For standard metrics
    low_frequency_ms: 10000 # For background metrics

  # Performance alerts
  alerts:
    latency_threshold_ms: 500
    energy_threshold_watts: 100
    cache_miss_threshold: 0.3
    drift_threshold: 0.1
```

## Evolution Configuration

### evolution.yaml

```yaml
# Evolution Pipeline
evolution_pipeline:
  enabled: true

  # Sandboxed evolution
  sandbox:
    isolation_level: maximum
    resource_limits:
      cpu_cores: 2
      memory_gb: 4
      disk_gb: 10
      timeout_hours: 24

  # Neural Architecture Search
  nas:
    enabled: true
    search_space: efficient # minimal, efficient, comprehensive
    max_iterations: 100
    convergence_threshold: 0.01

  # Knowledge distillation
  knowledge_distillation:
    enabled: true
    teacher_student_ratio: 10 # Teacher model size / Student model size
    distillation_temperature: 3.0
    alpha: 0.7 # Distillation loss weight

  # Meta-learning
  meta_learning:
    enabled: true
    learning_rate: 0.001
    adaptation_steps: 5
    meta_batch_size: 16

# Model Deployment
deployment:
  # Attestation and signing
  attestation:
    required: true
    signing_algorithm: "ECDSA-P384"
    verification_strict: true

  # Gradual rollout
  rollout:
    strategy: "canary" # canary, blue_green, rolling
    canary_percentage: 5
    rollout_stages: [5, 25, 50, 100]
    stage_duration_minutes: 30

  # Automatic rollback
  rollback:
    enabled: true
    performance_threshold: 0.95 # Rollback if performance drops below this
    error_rate_threshold: 0.05 # Rollback if error rate exceeds this
    monitoring_window_minutes: 15

# Safety Constraints
safety:
  # Evolution bounds
  bounds:
    max_model_size_change: 0.2 # Maximum 20% size change
    max_accuracy_drop: 0.05 # Maximum 5% accuracy drop
    max_latency_increase: 0.1 # Maximum 10% latency increase

  # Golden image management
  golden_image:
    creation_interval_hours: 24
    retention_count: 10
    verification_required: true

  # Explainability requirements
  explainability:
    required: true
    detail_level: medium # minimal, medium, comprehensive
    audit_trail: true
```

## Monitoring Configuration

### monitoring.yaml

```yaml
# System Monitoring
system_monitoring:
  enabled: true

  # Health checks
  health_checks:
    interval_seconds: 30
    timeout_seconds: 10
    failure_threshold: 3

  # Metrics collection
  metrics:
    # Performance metrics
    performance:
      latency: true
      throughput: true
      error_rates: true
      resource_utilization: true

    # Security metrics
    security:
      taint_levels: true
      consensus_health: true
      attestation_status: true
      threat_assessments: true

    # Evolution metrics
    evolution:
      model_drift: true
      deployment_success: true
      rollback_events: true
      performance_improvements: true

# Alerting System
alerting:
  enabled: true

  # Alert channels
  channels:
    console: true
    log_file: true
    email: false # Configure SMTP settings if enabled
    webhook: false # Configure webhook URL if enabled

  # Alert rules
  rules:
    # Critical alerts
    critical:
      system_failure: true
      security_breach: true
      consensus_failure: true
      covenant_activation: true

    # Warning alerts
    warning:
      high_latency: true
      resource_exhaustion: true
      taint_detection: true
      performance_degradation: true

    # Info alerts
    info:
      component_restart: true
      configuration_change: true
      evolution_completion: true

# Dashboard Configuration
dashboard:
  enabled: true
  refresh_interval_seconds: 5

  # Dashboard sections
  sections:
    system_overview: true
    component_status: true
    performance_metrics: true
    security_status: true
    evolution_pipeline: true

  # Data retention
  retention:
    real_time_hours: 24
    historical_days: 30
    aggregated_months: 12

# Log Management
logging:
  # Log levels per component
  levels:
    system: INFO
    super_ai_alpha: INFO
    super_ai_omega: INFO
    bridger: WARNING
    sentinel: INFO
    interpreter: INFO
    architect: INFO
    warden: WARNING
    chronicler: INFO
    umbra: INFO
    persona: INFO

  # Log rotation
  rotation:
    max_size_mb: 100
    max_files: 10
    compression: true

  # Log forwarding
  forwarding:
    enabled: false
    destination: "syslog" # syslog, elasticsearch, custom
    format: "json" # text, json, structured
```

## Configuration Management

### Validation and Testing

```bash
# Validate configuration files
python -m obsidian_os.config.validate

# Test configuration changes
python -m obsidian_os.config.test_changes --dry-run

# Apply configuration changes
python -m obsidian_os.config.apply_changes

# Rollback configuration
python -m obsidian_os.config.rollback --version <timestamp>
```

### Configuration Backup and Restore

```bash
# Backup current configuration
python -m obsidian_os.config.backup

# Restore configuration from backup
python -m obsidian_os.config.restore --backup <timestamp>

# Export configuration for migration
python -m obsidian_os.config.export --format yaml

# Import configuration
python -m obsidian_os.config.import --file config_export.yaml
```

### Environment-Specific Configuration

```bash
# Set environment
export OBSIDIAN_ENV=production

# Load environment-specific config
python -m obsidian_os.config.load_env --env production

# Validate environment configuration
python -m obsidian_os.config.validate_env --env production
```

## Best Practices

### 1. Configuration Security

- Keep sensitive configuration files with restricted permissions (600)
- Use environment variables for secrets
- Regularly rotate cryptographic keys
- Backup configuration changes

### 2. Performance Tuning

- Start with conservative settings and gradually optimize
- Monitor system performance after configuration changes
- Use adaptive fidelity to balance performance and accuracy
- Regularly review and adjust resource allocations

### 3. Change Management

- Always validate configuration before applying
- Test changes in development environment first
- Maintain configuration version history
- Document all configuration changes

### 4. Monitoring and Alerting

- Configure appropriate alert thresholds
- Monitor configuration drift
- Set up automated configuration validation
- Regularly review and update monitoring rules
